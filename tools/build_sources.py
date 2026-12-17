"""Keep sources.csv in step with questions.json.

sources.csv has one row per distinct reference title used in questions.json
(joined on the exact `references[].title` string), plus study references that
are not cited (such as ISC2's suggested books). This script recomputes the two
derived columns, `domains` and `times_cited`, and checks that:

  * every title cited in questions.json has a row in sources.csv
  * no title or source_id appears twice
  * every row has the required columns filled in

Usage (from the repo root):
  python -I tools/build_sources.py            # recompute and rewrite sources.csv
  python -I tools/build_sources.py --check    # exit 1 if anything is missing or out of date
"""
import argparse
import collections
import csv
import io
import json
import sys

COLUMNS = ["source_id", "title", "collection", "publisher", "source_type", "published",
           "url", "access", "isc2_listed", "domains", "times_cited", "notes"]
REQUIRED = ["source_id", "title", "publisher", "source_type", "access", "isc2_listed"]
SOURCE_TYPES = {"regulation", "standard", "government framework", "government guidance",
                "industry framework", "industry guidance", "specification", "knowledge base",
                "research paper", "book", "documentation", "article", "code of ethics", "tool"}
ACCESS = {"free", "paid", "free registration"}


def read_sources(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            sys.exit(f"{path}: columns must be exactly: {','.join(COLUMNS)}\n  found: {reader.fieldnames}")
        return list(reader)


def write_sources(path, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(buf.getvalue())


def citations(bank):
    """title -> (set of domains, number of questions citing it)"""
    doms = collections.defaultdict(set)
    count = collections.Counter()
    for dom in bank["domains"]:
        for q in dom["questions"]:
            for title in {r["title"] for r in q["references"]}:
                doms[title].add(dom["domain"])
                count[title] += 1
    return doms, count


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", default="questions.json")
    ap.add_argument("--sources", default="sources.csv")
    ap.add_argument("--check", action="store_true", help="report problems and exit 1 instead of rewriting")
    args = ap.parse_args()

    bank = json.load(open(args.bank, encoding="utf-8"))
    rows = read_sources(args.sources)
    doms, count = citations(bank)
    errors, notes = [], []

    seen_title, seen_id = {}, {}
    for i, r in enumerate(rows, 2):
        for col in REQUIRED:
            if not r[col].strip():
                errors.append(f"line {i}: '{col}' is empty ({r['title'][:60]})")
        if r["source_type"] and r["source_type"] not in SOURCE_TYPES:
            errors.append(f"line {i}: unknown source_type '{r['source_type']}' (use one of: {', '.join(sorted(SOURCE_TYPES))})")
        if r["access"] and r["access"] not in ACCESS:
            errors.append(f"line {i}: access must be one of {sorted(ACCESS)}")
        if r["isc2_listed"] not in ("yes", "no"):
            errors.append(f"line {i}: isc2_listed must be yes or no")
        if r["url"] and not r["url"].startswith(("http://", "https://")):
            errors.append(f"line {i}: url must start with http(s)://")
        if r["title"] in seen_title:
            errors.append(f"line {i}: duplicate title (first on line {seen_title[r['title']]}): {r['title'][:80]}")
        seen_title.setdefault(r["title"], i)
        if r["source_id"] in seen_id:
            errors.append(f"line {i}: duplicate source_id {r['source_id']} (first on line {seen_id[r['source_id']]})")
        seen_id.setdefault(r["source_id"], i)

    for title in sorted(set(count) - set(seen_title)):
        errors.append(f"cited in questions.json but missing from sources.csv: {title}")

    stale = 0
    for r in rows:
        d = ";".join(str(x) for x in sorted(doms.get(r["title"], ())))
        n = str(count.get(r["title"], 0))
        if (r["domains"], r["times_cited"]) != (d, n):
            stale += 1
            r["domains"], r["times_cited"] = d, n
        if n == "0" and r["isc2_listed"] != "yes":
            notes.append(f"not cited by any question: {r['title'][:90]}")

    for n in notes:
        print("note:", n)
    for e in errors:
        print("ERROR:", e)
    cited = sum(1 for r in rows if r["times_cited"] != "0")
    print(f"{len(rows)} rows, {cited} cited, {len(rows) - cited} uncited; {stale} rows had out-of-date counts")

    if args.check:
        if errors or stale:
            if stale:
                print("Run without --check to update the domains/times_cited columns.")
            sys.exit(1)
        return
    if errors:
        sys.exit(1)
    write_sources(args.sources, rows)
    print(f"wrote {args.sources}")


if __name__ == "__main__":
    main()
