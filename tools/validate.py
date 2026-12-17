"""Validate the question bank, or a drafts file of new questions.

Checks every question against the format in README.md ("JSON format") and the
writing rules in README.md ("Difficulty levels"), checks that every reference
title has a row in sources.csv, and looks for near-duplicate questions.

Usage (from the repo root):
  python -I tools/validate.py                         # the whole bank (questions.json)
  python -I tools/validate.py --draft _drafts/d3.json --domain 3 \
         --extra-sources _drafts/sources_new_d3.csv   # a drafts file while writing
  python -I tools/validate.py --draft ... --final     # also enforce the targets in --targets
  python -I tools/validate.py --check-urls            # also request every URL in sources.csv

A drafts file is a JSON array of question objects without "number". Each draft
question also carries "_subtopic", the exact outline bullet it covers (checked
against --outline); the merge step strips it.

Exit status is 1 if there are errors. Warnings never fail the run unless --final.
"""
import argparse
import collections
import concurrent.futures
import csv
import difflib
import json
import re
import sys
import urllib.error
import urllib.request

LEVELS = ("easy", "medium", "hard")
TYPES = ("multiple_choice", "true_false")
BANK_KEYS = ["number", "objective", "type", "difficulty", "question", "options", "answer",
             "explanation", "references"]
REF_KEYS = {"title", "url", "section", "page"}
BANNED_OPTIONS = re.compile(r"\b(all|none|both|neither) of the (above|these|options)\b|^(a|b) and (b|c|d)$", re.I)
PAGE_RE = re.compile(r"^[0-9ivxlcdmA-H]+(-[0-9]+)?(\s*[-–,]\s*[0-9ivxlcdmA-H]+(-[0-9]+)?)*$", re.I)
STOP = set("""a an the of to in on for and or but with by from as at is are was were be been being this that these
which what who whom whose when where why how most best least first following does do did can could should would will
it its into than then there their they them such any all each other not no only also about under over between""".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-']+", text.lower()) if w not in STOP and len(w) > 2}


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


def load_source_titles(paths):
    titles = {}
    for p in paths:
        with open(p, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                titles[row["title"]] = row.get("url", "")
    return titles


def check_question(q, where, objectives, titles, rep, draft, outline):
    keys = list(q.keys())
    expected = [k for k in BANK_KEYS if not (draft and k == "number")]
    extra = set(keys) - set(expected) - ({"_subtopic"} if draft else set())
    missing = set(expected) - set(keys)
    if missing:
        rep.err(where, f"missing keys {sorted(missing)}")
        return
    if extra:
        rep.err(where, f"unexpected keys {sorted(extra)}")
    if not draft and not isinstance(q["number"], int):
        rep.err(where, "number must be an integer")
    if q["objective"] not in objectives:
        rep.err(where, f"objective {q['objective']} is not in this domain")
    if q["type"] not in TYPES:
        rep.err(where, f"type must be one of {TYPES}")
    if q["difficulty"] not in LEVELS:
        rep.err(where, f"difficulty must be one of {LEVELS}")
    for k in ("question", "explanation", "answer"):
        if not isinstance(q[k], str) or not q[k].strip():
            rep.err(where, f"{k} must be a non-empty string")
            return
    if q["question"] != q["question"].strip() or "  " in q["question"]:
        rep.warn(where, "question has stray whitespace")
    text = json.dumps({k: q[k] for k in ("question", "options", "answer", "explanation", "references")}, ensure_ascii=False)
    odd = sorted({c for c in text if ord(c) > 126})
    if odd:
        rep.err(where, f"use plain ASCII (straight quotes, '-' not dashes); found {''.join(odd)!r}")
    if len(q["explanation"]) < 120:
        rep.warn(where, "explanation is very short (under 120 characters)")
    opts = q["options"]
    if not isinstance(opts, list) or not all(isinstance(o, str) and o.strip() for o in opts):
        rep.err(where, "options must be a list of non-empty strings")
        return
    if q["type"] == "true_false":
        if opts != ["True", "False"]:
            rep.err(where, 'true_false options must be exactly ["True", "False"]')
    else:
        if len(opts) != 4:
            rep.err(where, f"multiple_choice needs exactly 4 options (has {len(opts)})")
        if len({o.strip().lower() for o in opts}) != len(opts):
            rep.err(where, "options are not unique")
        for o in opts:
            if BANNED_OPTIONS.search(o.strip()):
                rep.err(where, f"option uses a banned pattern: {o!r}")
        if q["answer"] in opts:
            others = [len(o) for o in opts if o != q["answer"]]
            if others and len(q["answer"]) > 1.6 * (sum(others) / len(others)) and len(q["answer"]) > 40:
                rep.warn(where, "correct option is much longer than the distractors (gives the answer away)")
    if q["answer"] not in opts:
        rep.err(where, "answer does not exactly match any option")
    refs = q["references"]
    if not isinstance(refs, list) or not refs:
        rep.err(where, "references must be a non-empty list")
        return
    if draft and len(refs) > 3:
        rep.warn(where, "more than 3 references")
    for i, r in enumerate(refs):
        w = f"{where} ref[{i}]"
        if not isinstance(r, dict) or set(r) != REF_KEYS:
            rep.err(w, f"reference must have exactly the keys {sorted(REF_KEYS)}")
            continue
        if not isinstance(r["title"], str) or not r["title"].strip():
            rep.err(w, "title is empty")
        elif titles is not None and r["title"] not in titles:
            rep.err(w, f"title not in sources.csv (add a row or use the exact existing title): {r['title'][:100]}")
        elif titles is not None and (titles[r["title"]] or None) != r["url"]:
            rep.warn(w, f"url differs from sources.csv row ({titles[r['title']] or 'empty'})")
        if r["url"] is not None and not (isinstance(r["url"], str) and r["url"].startswith(("http://", "https://"))):
            rep.err(w, "url must be null or an http(s) URL")
        if not isinstance(r["section"], str) or not r["section"].strip():
            rep.err(w, "section is required")
        if r["page"] is not None:
            if not isinstance(r["page"], str):
                rep.err(w, "page must be a string or null")
            elif not PAGE_RE.match(r["page"].strip()):
                rep.warn(w, f"unusual page value {r['page']!r}")
    if draft and outline is not None:
        sub = q.get("_subtopic")
        allowed = outline.get(q["objective"], [])
        if not sub:
            rep.err(where, "_subtopic is missing")
        elif sub not in allowed:
            rep.err(where, f"_subtopic is not an outline bullet of {q['objective']}: {sub[:80]!r}")


def balance(qs, where, rep, strict):
    """Answer-position, longest-option and True/False balance for a set of questions."""
    add = rep.err if strict else rep.warn
    mc = [q for q in qs if q.get("type") == "multiple_choice" and q.get("answer") in q.get("options", [])]
    tf = [q for q in qs if q.get("type") == "true_false"]
    if len(mc) >= 20:
        pos = collections.Counter(q["options"].index(q["answer"]) for q in mc)
        shares = {"ABCD"[i]: pos.get(i, 0) / len(mc) for i in range(4)}
        bad = {k: f"{v:.0%}" for k, v in shares.items() if not 0.20 <= v <= 0.30}
        if bad:
            add(where, f"correct-answer positions outside 20-30%: {bad} (counts {dict(sorted(pos.items()))})")
        longest = sum(1 for q in mc if len(q["answer"]) == max(len(o) for o in q["options"]))
        if longest / len(mc) > 0.35:
            add(where, f"correct answer is the longest option in {longest}/{len(mc)} ({longest / len(mc):.0%}); keep it at or under 35%")
    if len(tf) >= 10:
        t = sum(1 for q in tf if q["answer"] == "True") / len(tf)
        if not 0.40 <= t <= 0.60:
            add(where, f"true/false answers are {t:.0%} True; keep 40-60%")


def check_targets(qs, dom_no, targets, where, rep, strict, outline):
    """With strict (--final), every shortfall or overshoot is an error. Otherwise,
    print one compact progress summary and only flag overshoots."""
    t = targets.get(str(dom_no))
    if not t:
        return
    gaps = []

    def compare(label, have, want):
        if have > want:
            rep.err(where, f"{label}: {have} written but the target is {want} (over target)")
        elif have < want:
            gaps.append(f"{label} {have}/{want}")
            if strict:
                rep.err(where, f"{label}: {have} of {want} written")

    by_obj = collections.Counter(q.get("objective") for q in qs)
    for obj, n in t["objectives"].items():
        compare(f"objective {obj}", by_obj.get(obj, 0), n)
    by_type = collections.Counter(q.get("type") for q in qs)
    for k, n in t["types"].items():
        compare(k, by_type.get(k, 0), n)
    by_lvl = collections.Counter(q.get("difficulty") for q in qs)
    for k, n in t["difficulty"].items():
        compare(k, by_lvl.get(k, 0), n)
    if outline is not None:
        minimum = t.get("min_per_subtopic", 4)
        sub = collections.Counter((q.get("objective"), q.get("_subtopic")) for q in qs)
        thin = []
        for obj in t["objectives"]:
            for b in outline.get(obj, []):
                if sub.get((obj, b), 0) < minimum:
                    thin.append(f"{obj} '{b[:50]}' {sub.get((obj, b), 0)}/{minimum}")
        if thin:
            if strict:
                for x in thin:
                    rep.err(where, f"sub-topic under the minimum: {x}")
            else:
                gaps.append(f"{len(thin)} sub-topics under {minimum}")
    if gaps and not strict:
        print(f"progress {where}: still to write -> " + "; ".join(gaps))


def near_duplicates(new, pool, rep, jac=0.6, ratio=0.85):
    """new, pool: lists of (id, question dict). Compares each new item with pool and later new items."""
    prepared = [(i, q, words(q["question"]), q["question"].lower()) for i, q in pool]
    new_prep = [(i, q, words(q["question"]), q["question"].lower()) for i, q in new]
    seen = set()
    for a_idx, (ia, qa, wa, la) in enumerate(new_prep):
        candidates = prepared + new_prep[a_idx + 1:]
        for ib, qb, wb, lb in candidates:
            if ia == ib or (ib, ia) in seen or not wa or not wb:
                continue
            j = len(wa & wb) / len(wa | wb)
            if j < 0.45:
                continue
            r = difflib.SequenceMatcher(None, la, lb).ratio()
            same_answer = qa.get("answer", "").strip().lower() == qb.get("answer", "").strip().lower() and qa.get("type") == "multiple_choice"
            if j >= jac or r >= ratio or (same_answer and j >= 0.5):
                seen.add((ia, ib))
                rep.warn(f"{ia}", f"possible near-duplicate of {ib} (word overlap {j:.2f}, text similarity {r:.2f})")


def check_urls(titles):
    urls = sorted({u for u in titles.values() if u})
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

    def fetch(u):
        req = urllib.request.Request(u, headers={"User-Agent": ua, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return u, resp.status
        except urllib.error.HTTPError as e:
            return u, e.code
        except Exception as e:  # noqa: BLE001 - report any network failure
            return u, type(e).__name__

    bad = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for u, status in ex.map(fetch, urls):
            if status != 200:
                bad.append((u, status))
    print(f"\nChecked {len(urls)} URLs: {len(urls) - len(bad)} returned 200")
    for u, s in bad:
        print(f"  {s}  {u}")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", default="questions.json")
    ap.add_argument("--sources", default="sources.csv")
    ap.add_argument("--extra-sources", nargs="*", default=[], help="more CSV files with the same columns (drafts)")
    ap.add_argument("--draft", help="a drafts file (JSON array of new questions) to validate")
    ap.add_argument("--domain", type=int, help="domain number of --draft")
    ap.add_argument("--outline", default="_drafts/outline.json", help="objective -> list of outline bullets")
    ap.add_argument("--targets", default="_drafts/targets.json", help="per-domain targets for new questions")
    ap.add_argument("--final", action="store_true", help="treat target and balance shortfalls as errors")
    ap.add_argument("--new-from", type=int, default=None,
                    help="bank mode: also check targets/balance for questions numbered >= N in each domain")
    ap.add_argument("--no-dups", action="store_true", help="skip the near-duplicate scan")
    ap.add_argument("--check-urls", action="store_true")
    args = ap.parse_args()

    rep = Report()
    bank = json.load(open(args.bank, encoding="utf-8"))
    titles = load_source_titles([args.sources] + args.extra_sources)

    def optional_json(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except FileNotFoundError:
            return None

    outline = optional_json(args.outline)
    targets = optional_json(args.targets) or {}

    if args.draft:
        if not args.domain:
            sys.exit("--draft needs --domain")
        dom = next((d for d in bank["domains"] if d["domain"] == args.domain), None)
        if dom is None:
            sys.exit(f"domain {args.domain} not in {args.bank}")
        draft = json.load(open(args.draft, encoding="utf-8"))
        if not isinstance(draft, list):
            sys.exit("a drafts file must be a JSON array of questions")
        for i, q in enumerate(draft):
            check_question(q, f"draft[{i}]", dom["objectives"], titles, rep, True, outline)
        good = [q for q in draft if isinstance(q, dict) and "question" in q]
        balance(good, f"D{args.domain} drafts", rep, args.final)
        check_targets(good, args.domain, targets, f"D{args.domain} drafts", rep, args.final, outline)
        if not args.no_dups:
            pool = [(f"{d['domain']}-{q['number']}", q) for d in bank["domains"] for q in d["questions"]]
            near_duplicates([(f"draft[{i}]", q) for i, q in enumerate(draft) if isinstance(q, dict) and "question" in q], pool, rep)
        summary = collections.Counter((q.get("type"), q.get("difficulty")) for q in good)
        print(f"Draft D{args.domain}: {len(draft)} questions | " +
              ", ".join(f"{t}/{l}: {n}" for (t, l), n in sorted(summary.items(), key=str)))
    else:
        for dom in bank["domains"]:
            nums = [q.get("number") for q in dom["questions"]]
            if len(set(nums)) != len(nums):
                rep.err(f"D{dom['domain']}", "duplicate question numbers")
            if nums != list(range(1, len(nums) + 1)):
                rep.warn(f"D{dom['domain']}", "numbers are not 1..N in order")
            for q in dom["questions"]:
                check_question(q, f"{dom['domain']}-{q.get('number')}", dom["objectives"], titles, rep, False, None)
            balance(dom["questions"], f"D{dom['domain']} (all)", rep, False)
            if args.new_from:
                new = [q for q in dom["questions"] if q.get("number", 0) >= args.new_from]
                balance(new, f"D{dom['domain']} (new)", rep, args.final)
                check_targets(new, dom["domain"], targets, f"D{dom['domain']} (new)", rep, args.final, None)
        if not args.no_dups:
            allq = [(f"{d['domain']}-{q['number']}", q) for d in bank["domains"] for q in d["questions"]]
            near_duplicates(allq, [], rep)
        total = sum(len(d["questions"]) for d in bank["domains"])
        types = collections.Counter(q["type"] for d in bank["domains"] for q in d["questions"])
        lv = collections.Counter(q.get("difficulty", "medium") for d in bank["domains"] for q in d["questions"])
        print(f"Bank {bank.get('version')}: {total} questions | " +
              " | ".join(f"D{d['domain']}: {len(d['questions'])}" for d in bank["domains"]) +
              f"\n  types {dict(types)} | difficulty {dict(lv)}")

    for w in rep.warnings:
        print("warning:", w)
    for e in rep.errors:
        print("ERROR:", e)
    print(f"{len(rep.errors)} errors, {len(rep.warnings)} warnings")

    if args.check_urls:
        check_urls(titles)
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
