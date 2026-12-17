"""Proofread the question bank and list anything broken or suspicious.

What this file is for
---------------------
The quiz page (index.html) believes whatever questions.json tells it. If a
question says the right answer is "Least privilege" but none of the four
choices says exactly that, the page will still show the question, and everyone
who answers it will be marked wrong. This script reads every question the way
a careful proofreader would and prints a list of problems, so they can be fixed
before anyone studies from them.

It is a tool for people who edit the questions. The website never runs it, and
nobody needs Python to take a quiz.

What it looks for, in plain terms
---------------------------------
  * Every question has all of its parts (question text, options, answer,
    explanation, references) and nothing extra.
  * The answer is word-for-word one of the options.
  * A multiple-choice question has four different options. A true/false
    question has exactly "True" and "False".
  * No "all of the above" or "none of the above" style options.
  * The text is plain ASCII (straight quotes, "-" instead of long dashes).
  * Every reference names a source that has a row in sources.csv.
  * No two questions are near-copies of each other.
  * The right answers are spread out fairly: not usually "B", not usually the
    longest option, and true/false answers not mostly "True". A test-taker
    should not be able to guess well from patterns like these.

Errors and warnings
-------------------
An ERROR is something definitely wrong, such as an answer that matches no
option. A warning is worth a look but may be fine, such as two questions that
read alike but test different things. The run fails (exit status 1) only when
there is at least one error.

How to run it
-------------
From the repo root, with Python 3 (standard library only, nothing to install):

  python -I tools/validate.py                    # check questions.json
  python -I tools/validate.py --check-urls       # ...and visit every source URL
  python -I tools/validate.py --new-from 51      # ...and check balance of questions 51+
  python -I tools/validate.py --draft _drafts/d3.json --domain 3 \
         --extra-sources _drafts/sources_new_d3.csv    # check a batch of drafts
  python -I tools/validate.py --help             # this text plus the option list

The -I flag runs Python in isolated mode, which ignores environment variables
and keeps the current folder off the import path. It is a precaution, not a
requirement.

Two modes
---------
Bank mode (the default) checks questions.json as it stands. Every question in
every domain gets the per-question checks, each domain gets the answer-balance
checks as a whole, and the whole bank is scanned for near-duplicates. With
--new-from N it also runs the balance checks, and the target checks if a
targets file exists, on just the questions numbered N and up in each domain.

Draft mode (--draft FILE --domain N) is for writing a large batch of questions
in a separate file before adding them to the bank. That is how questions
51-250 were written for version 0.4.0. Each draft gets the same per-question
checks, the batch gets the balance checks, and each draft is compared with
every question already in the bank (and with the later drafts) for
near-duplicates. If an outline file and a targets file are present, it also
checks that the batch covers the exam outline and meets its quotas.

Inputs
------
  questions.json (--bank PATH)
      The question bank, in the format described in README.md under "JSON
      format". Read in both modes, never written. In draft mode it supplies
      the domain's list of objectives and the existing questions to compare
      drafts against.

  sources.csv (--sources PATH)
      The list of cited sources. Only the "title" and "url" columns are used:
      a reference's title must exactly equal a row's title, and a reference's
      url should equal that row's url.

  --extra-sources PATH [PATH ...]
      More CSV files with the same columns as sources.csv, read the same way.
      Used in draft mode for new sources that a batch adds and that are not in
      sources.csv yet. A title found in several files takes the url from the
      last file read.

  --draft PATH  (draft mode; needs --domain)
      A JSON array of question objects in the bank format, except that drafts
      have no "number" (the merge step assigns numbers) and each one carries
      "_subtopic": the exact text of the exam-outline bullet it covers.

  --domain N  (draft mode)
      The domain the drafts belong to, 1-6. Their "objective" values must be
      objectives of this domain in questions.json.

  --outline PATH  (default _drafts/outline.json; optional)
      A JSON object mapping each objective ID to the list of sub-topic bullets
      under it in the official exam outline, for example
          {"1.1": ["AI types, evolution, and the broader AI ecosystem", ...]}
      In draft mode, each draft's "_subtopic" must be one of the bullets for
      its objective. If the file is missing, those checks are skipped.

  --targets PATH  (default _drafts/targets.json; optional)
      A JSON object of quotas for new questions, keyed by domain number:
          {"1": {"objectives": {"1.1": 29, "1.2": 40, ...},
                 "types": {"multiple_choice": 150, "true_false": 50},
                 "difficulty": {"easy": 40, "medium": 100, "hard": 60},
                 "min_per_subtopic": 4}, ...}
      If the file is missing, the quota checks are skipped.

  --final
      Turns shortfalls into errors. Without it, a batch still being written
      only gets one "progress" line listing what is left, and balance problems
      are warnings. With it, every quota shortfall, sub-topic below the
      minimum and balance problem is an error. In bank mode it only affects
      the --new-from checks.

  --new-from N  (bank mode)
      Also run the balance checks, and the quota checks if a targets file
      exists, on questions numbered N and up in each domain.

  --no-dups
      Skip the near-duplicate scan, which is the slowest check.

  --check-urls
      After the other checks, request every URL in the sources files (12 at a
      time, 30-second timeout, sent with a browser User-Agent) and list each
      one that did not answer HTTP 200. Some publishers (ISO, EUR-Lex, HHS)
      refuse scripted requests, so a 403 or 202 from them is expected.

The _drafts/ folder is in .gitignore, so the default outline and targets files
exist only on the computer where a batch was written. Without them every other
check still runs.

Outputs
-------
Nothing is written to disk. Everything goes to standard output:

  * A summary. Bank mode:
        Bank 0.4.0: 1500 questions | D1: 250 | D2: 250 | ...
          types {...} | difficulty {...}
    Draft mode:
        Draft D3: 200 questions | multiple_choice/easy: 30, ...
  * Draft mode or --new-from, without --final, when a targets file exists and
    the batch is short of its quotas:
        progress D3 drafts: still to write -> objective 3.2 12/30; hard 41/60
  * One line per warning:  warning: <where>: <message>
  * One line per error:    ERROR: <where>: <message>
  * A count:               N errors, M warnings
  * With --check-urls: how many URLs returned 200, then one line per URL that
    did not, showing the HTTP status code or the network error's name.

<where> says what the message is about: a question ID such as 3-47, a draft
position such as draft[12] (counted from 0), a reference such as 3-47 ref[0],
or a group such as "D3 (all)", "D3 (new)" or "D3 drafts".

Exit status: 1 if there was at least one error, otherwise 0. URL failures are
printed but do not change the exit status. The script also stops with a
message (exit status 1) if --draft is given without --domain, the domain is not
in questions.json, or the drafts file is not a JSON array.

How the checks work, in detail
------------------------------
Per question (check_question). These are errors unless marked as warnings:
  * Keys: exactly number, objective, type, difficulty, question, options,
    answer, explanation, references (drafts: no number, plus _subtopic). A
    question missing a key gets no further checks.
  * number is an integer (bank mode); objective belongs to the domain; type is
    multiple_choice or true_false; difficulty is easy, medium or hard;
    question, explanation and answer are non-empty strings.
  * Every character of the question, options, answer, explanation and
    references is ASCII (code 126 or lower).
  * multiple_choice: exactly 4 options, unique ignoring case and surrounding
    spaces, none matching BANNED_OPTIONS. true_false: options are exactly
    ["True", "False"]. Either way the answer equals one option exactly.
  * references: a non-empty list. Each one has exactly the keys title, url,
    section and page; its title is in the sources files; url is null or starts
    with http:// or https://; section is a non-empty string; page is a string
    or null.
  * Warnings: stray spaces in the question; an explanation under 120
    characters; a correct option over 40 characters and more than 1.6 times
    the average length of the other options (its length gives it away); a url
    that differs from the sources.csv row's url; a page value that does not
    look like a page number (see PAGE_RE); more than 3 references (drafts).
  * Drafts, when an outline is loaded: _subtopic must exist and be one of the
    outline bullets for the question's objective.

Per bank domain: question numbers must not repeat (error) and should run 1..N
in order (warning).

Balance (balance), for a group of questions:
  * At least 20 multiple-choice questions: the correct answer should sit in
    each position A-D 20-30% of the time, and be the longest option (ties
    count as longest) in no more than 35% of them.
  * At least 10 true/false questions: 40-60% should have the answer True.
  * Smaller groups are skipped, since percentages of a few questions mean
    little. Problems are warnings, or errors for --new-from and draft groups
    under --final.

Quotas (check_targets): question counts per objective, per type and per
difficulty must equal the targets. Going over a target is always an error,
because a batch is meant to hit its numbers exactly. In draft mode with an
outline, every outline bullet must also be covered at least
"min_per_subtopic" times (default 4).

Near-duplicates (near_duplicates): each question's text is lower-cased and
cut down to a set of meaningful words (3+ characters, common words in STOP
removed). Pairs whose word sets share less than 45% (Jaccard similarity: words
in both divided by words in either) are skipped. A pair is flagged when the
word overlap is at least 0.60, or the character-level similarity of the full
texts (difflib.SequenceMatcher ratio) is at least 0.85, or both are
multiple-choice questions with the same correct answer and the word overlap is
at least 0.50. Each flag is a warning: similar wording is sometimes fine.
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

# Allowed values of a question's "difficulty" and "type" fields.
LEVELS = ("easy", "medium", "hard")
TYPES = ("multiple_choice", "true_false")
# The keys every question in questions.json must have (drafts omit "number").
BANK_KEYS = ["number", "objective", "type", "difficulty", "question", "options", "answer",
             "explanation", "references"]
# The keys every reference object must have.
REF_KEYS = {"title", "url", "section", "page"}
# Option wording that is not allowed: "all/none/both/neither of the above/these/options",
# and options that just combine other options, such as "A and B".
BANNED_OPTIONS = re.compile(r"\b(all|none|both|neither) of the (above|these|options)\b|^(a|b) and (b|c|d)$", re.I)
# What a page value should look like: numbers or roman numerals (or an appendix
# letter A-H), with an optional "-N" chapter-page part, joined into ranges or
# lists by "-", an en dash or ",". Matches "12", "61-66", "xi", "A-3", "4-2, 4-5".
PAGE_RE = re.compile(r"^[0-9ivxlcdmA-H]+(-[0-9]+)?(\s*[-–,]\s*[0-9ivxlcdmA-H]+(-[0-9]+)?)*$", re.I)
# Common words ignored when comparing questions for near-duplicates, so that two
# questions do not look alike just because both say "which of the following".
STOP = set("""a an the of to in on for and or but with by from as at is are was were be been being this that these
which what who whom whose when where why how most best least first following does do did can could should would will
it its into than then there their they them such any all each other not no only also about under over between""".split())


def words(text):
    """Return the set of meaningful words in a piece of text.

    The text is lower-cased and split into words made of letters, digits,
    hyphens and apostrophes. Words in STOP and words of one or two characters
    are dropped, since they say little about what a question is asking.
    Used by near_duplicates to compare questions.

    Input:  text (str), for example a question's text.
    Output: a set of str.
    """
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-']+", text.lower()) if w not in STOP and len(w) > 2}


class Report:
    """Collects the problems found during a run.

    Each check calls err() or warn() instead of printing straight away, so
    main() can print all warnings, then all errors, then the totals, and pick
    the exit status from whether any errors were found.

    Attributes:
        errors:   list of str, each "<where>: <message>".
        warnings: list of str, same form.
    """

    def __init__(self):
        """Start with no errors and no warnings."""
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        """Record an error: something definitely wrong that fails the run.

        Inputs: where (str), what the problem is about, such as "3-47" or
                "D3 (new)"; msg (str), what is wrong.
        Output: none; appends "<where>: <msg>" to self.errors.
        """
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        """Record a warning: worth a look, but does not fail the run.

        Inputs and output are the same as err(), but go to self.warnings.
        """
        self.warnings.append(f"{where}: {msg}")


def load_source_titles(paths):
    """Read the sources CSV files and map each title to its URL.

    Input:  paths (list of str), CSV files with at least "title" and "url"
            columns, such as sources.csv. They are read as UTF-8; a leading
            byte-order mark (which sources.csv has) is ignored.
    Output: dict of title (str) -> url (str, "" when the row has no URL).
            If a title appears in more than one file, the last one read wins.

    Missing files are not caught: open() raises FileNotFoundError and the run
    stops, because without a sources list the reference checks are meaningless.
    """
    titles = {}
    for p in paths:
        with open(p, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                titles[row["title"]] = row.get("url", "")
    return titles


def check_question(q, where, objectives, titles, rep, draft, outline):
    """Run every per-question check on one question and record what fails.

    This covers what a single question must get right on its own: its keys,
    field types and allowed values, plain-ASCII text, options and answer, and
    references. The full list is in the module docstring under "Per question".

    Inputs:
        q          (dict) one question object from questions.json or a drafts file.
        where      (str)  label used in messages, such as "3-47" or "draft[12]".
        objectives (dict) the domain's objectives, objective ID -> name; only
                   the keys are used, to check q["objective"].
        titles     (dict or None) title -> url from load_source_titles. None
                   skips the sources.csv lookup.
        rep        (Report) where errors and warnings are recorded.
        draft      (bool) True for a drafts file: "number" must be absent,
                   "_subtopic" is allowed, and more than 3 references is a
                   warning.
        outline    (dict or None) objective ID -> list of outline bullets.
                   Used only when draft is True, to check "_subtopic".

    Output: none. Results go into rep.

    When a problem means later checks would fail or crash (a missing key, an
    empty question text, options that are not a list of strings, an empty
    references list), the function records it and returns early.
    """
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
    """Check that a group of questions does not leak its answers through patterns.

    A test-taker who notices that the answer is usually C, or usually the
    longest option, or usually True, can score well without knowing anything.
    This checks the group as a whole:

      * With at least 20 multiple-choice questions, the correct answer should
        be in each position A-D 20-30% of the time, and should be the longest
        option (ties count) in at most 35% of them.
      * With at least 10 true/false questions, 40-60% should be True.

    Multiple-choice questions whose answer matches no option are left out
    (check_question already reports those).

    Inputs:
        qs     (list of dict) the questions to look at together, such as one
               domain or one drafts batch.
        where  (str) label for messages, such as "D3 (all)".
        rep    (Report) where problems are recorded.
        strict (bool) True records problems as errors, False as warnings.

    Output: none. Results go into rep.
    """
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
    """Compare a batch of new questions with its planned quotas.

    The quotas say how many questions the batch should have for each
    objective, each type and each difficulty, and how many times each outline
    sub-topic should be covered at minimum. Counts must match exactly.

    Inputs:
        qs      (list of dict) the batch: a drafts file, or bank questions
                numbered from --new-from.
        dom_no  (int) the domain number, used to look up its quotas.
        targets (dict) the parsed targets file, keyed by domain number as a
                string ("1".."6"); see --targets in the module docstring. If it
                has no entry for dom_no, nothing is checked.
        where   (str) label for messages, such as "D3 drafts".
        rep     (Report) where problems are recorded.
        strict  (bool) True (--final): every shortfall is an error. False:
                shortfalls are only summarized in one printed "progress" line,
                since a batch still being written is expected to be short.
        outline (dict or None) objective ID -> outline bullets. When given,
                each bullet of the domain's objectives must be the _subtopic of
                at least targets[dom_no]["min_per_subtopic"] (default 4)
                questions. Pass None when the questions have no _subtopic.

    Output: none returned. Problems go into rep; when not strict and something
    is short, one "progress <where>: still to write -> ..." line is printed.

    Going over a quota is an error even when not strict: a batch is planned to
    hit its numbers exactly, so overshooting one usually means a shortfall
    somewhere else.
    """
    t = targets.get(str(dom_no))
    if not t:
        return
    gaps = []

    def compare(label, have, want):
        """Record an overshoot as an error and a shortfall as a gap.

        Inputs: label (str) such as "objective 3.2" or "hard"; have (int) the
        count written; want (int) the target. A shortfall is added to the
        enclosing gaps list, and is also an error when strict.
        """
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
    """Warn about questions whose wording is very close to another question's.

    Two questions that ask the same thing in nearly the same words waste a
    student's time and can hint at each other's answers. Each question in new
    is compared with every question in pool and with every later question in
    new, so each pair is compared once.

    How "close" is measured:
      * Word overlap (Jaccard similarity): the meaningful words (see words())
        found in both questions, divided by those found in either. Pairs under
        0.45 are skipped straight away, since checking every pair the slow way
        would take too long.
      * Text similarity: difflib.SequenceMatcher's ratio of the two
        lower-cased question texts, from 0 (nothing alike) to 1 (identical).
      A pair is flagged when the word overlap is at least jac, or the text
      similarity is at least ratio, or both are multiple-choice questions with
      the same correct answer (ignoring case) and the word overlap is at least
      0.5.

    Inputs:
        new   (list of (str, dict)) (ID, question) pairs to check, such as
              ("3-47", {...}) or ("draft[12]", {...}).
        pool  (list of (str, dict)) pairs to compare against but not check
              among themselves, such as the existing bank in draft mode. Pass
              [] to compare new only with itself.
        rep   (Report) where warnings are recorded.
        jac   (float) word-overlap threshold, 0-1. Default 0.6.
        ratio (float) text-similarity threshold, 0-1. Default 0.85.

    Output: none. Each flagged pair adds one warning under the new question's
    ID, giving the other ID and both scores.
    """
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
    """Visit every source URL and report the ones that do not load.

    Links rot: pages move and documents get replaced. This requests each
    distinct non-empty URL once, 12 at a time, with a 30-second timeout and a
    browser User-Agent (some sites refuse requests that do not look like a
    browser). Redirects are followed, so a link that redirects to a working
    page counts as working.

    Input:  titles (dict) title -> url, from load_source_titles.
    Output: a list of (url, status) pairs for every URL that did not return
            HTTP 200, where status is the HTTP code (int) or the name of the
            network error (str), such as "URLError" or "TimeoutError". The
            same information is printed.

    A failure is not always a broken link: some publishers (ISO, EUR-Lex, HHS)
    block scripted requests, and single-page sites such as atlas.mitre.org can
    answer 404 to a script while working in a browser. Check failures by hand.
    """
    urls = sorted({u for u in titles.values() if u})
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

    def fetch(u):
        """Request one URL. Return (url, HTTP status code or error name)."""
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
    """Read the command line, run the checks for the chosen mode, print the report.

    Steps:
      1. Parse the options (listed in the module docstring and by --help).
      2. Load questions.json, the sources CSV files, and the optional outline
         and targets files.
      3. Draft mode (--draft): check each draft, the batch's balance and
         quotas, and near-duplicates against the bank. Bank mode: check each
         domain's numbering, every question, each domain's balance, the
         --new-from questions if asked, and near-duplicates across the bank.
      4. Print the summary, warnings, errors and counts.
      5. With --check-urls, check the source links.
      6. Exit with status 1 if any errors were recorded, otherwise 0.
    """
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", default="questions.json",
                    help="the question bank to check, or to compare drafts against (default: questions.json)")
    ap.add_argument("--sources", default="sources.csv",
                    help="CSV of sources; reference titles must match its 'title' column (default: sources.csv)")
    ap.add_argument("--extra-sources", nargs="*", default=[], help="more CSV files with the same columns (drafts)")
    ap.add_argument("--draft", help="a drafts file (JSON array of new questions) to validate")
    ap.add_argument("--domain", type=int, help="domain number (1-6) of --draft; required with --draft")
    ap.add_argument("--outline", default="_drafts/outline.json", help="objective -> list of outline bullets")
    ap.add_argument("--targets", default="_drafts/targets.json", help="per-domain targets for new questions")
    ap.add_argument("--final", action="store_true", help="treat target and balance shortfalls as errors")
    ap.add_argument("--new-from", type=int, default=None,
                    help="bank mode: also check targets/balance for questions numbered >= N in each domain")
    ap.add_argument("--no-dups", action="store_true", help="skip the near-duplicate scan")
    ap.add_argument("--check-urls", action="store_true",
                    help="also request every URL in the sources files and list those not returning HTTP 200")
    args = ap.parse_args()

    rep = Report()
    bank = json.load(open(args.bank, encoding="utf-8"))
    titles = load_source_titles([args.sources] + args.extra_sources)

    def optional_json(path):
        """Load a JSON file, or return None if it does not exist."""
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
