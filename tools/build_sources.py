"""Keep sources.csv matched up with the questions that cite it.

What this file is for
---------------------
Every question in questions.json says where its facts come from, in its
"references" list. sources.csv is the master list of those sources: one row
per standard, law, book, paper or web page, saying who published it, what kind
of source it is, whether it is free to read, and so on. The two files are
linked by the source's title, which must be spelled exactly the same in both.

Two columns in sources.csv are counts taken from the questions:

    domains       which domains have questions citing the source, e.g. "3;5"
    times_cited   how many questions cite it, e.g. "12"

Counting those by hand is slow and easy to get wrong, and they go out of date
whenever a question is added, removed or edited. This script recounts them,
and while it is reading both files it also catches mistakes such as a question
citing a source that has no row yet, or two rows with the same title.

Like validate.py, this is a tool for people who edit the questions. The quiz
page never reads sources.csv.

How to run it
-------------
From the repo root, with Python 3 (standard library only, nothing to install):

  python -I tools/build_sources.py            # recount, then rewrite sources.csv
  python -I tools/build_sources.py --check    # only report; change nothing
  python -I tools/build_sources.py --help     # this text plus the option list

Run it after changing questions.json. Use --check when you only want to know
whether sources.csv is up to date, for example before a commit.

Inputs
------
  questions.json (--bank PATH)
      Read only. For each question, the distinct titles in its "references"
      list are counted. A question that cites the same title twice (say, two
      sections of one document) counts once for that title.

  sources.csv (--sources PATH)
      Read, and rewritten unless --check is given. The header must be exactly
      the 12 columns in COLUMNS, in that order; otherwise the script stops
      with a message before doing anything else. The columns are described in
      README.md under "Sources".

  --check
      Report problems and exit, without writing anything.

Outputs
-------
Standard output:
  * "note: not cited by any question: <title>" for each row that no question
    cites and that is not on ISC2's suggested reference list (isc2_listed is
    not "yes"). Such rows are probably left over from an edit and can usually
    be deleted. Uncited ISC2-listed rows are kept on purpose, as study pointers.
  * "ERROR: <message>" for each rule broken (see "Rules" below).
  * A summary, for example:
        203 rows, 182 cited, 21 uncited; 0 rows had out-of-date counts
  * Without --check, when the file was written: "wrote sources.csv".
  * With --check, when counts were out of date: a reminder to run it again
    without --check.

The sources.csv file (only without --check, and only when there are no errors):
  * Every row is written back in the same order, with every column unchanged
    except domains and times_cited. The file is rewritten even when no count
    changed, which leaves it byte-for-byte the same if it was already in this
    format.
  * domains lists domain numbers in ascending order joined by ";" ("" when
    uncited). times_cited is a whole number ("0" when uncited).
  * The file is written as UTF-8 with a byte-order mark, so Excel shows
    accented names correctly, with LF line endings, and with quotes only
    around fields that need them (those containing a comma, quote or line
    break).

Exit status:
  * Without --check: 1 if there were errors (and the file was not written),
    otherwise 0.
  * With --check: 1 if there were errors or any row's counts were out of date,
    otherwise 0.
  * A wrong header stops the script straight away with exit status 1.

Rules
-----
Each of these is an ERROR. Line numbers count the header as line 1 and assume
no field spans more than one line.
  * These columns must not be empty: source_id, title, publisher, source_type,
    access, isc2_listed.
  * source_type must be one of SOURCE_TYPES; access must be one of ACCESS;
    isc2_listed must be "yes" or "no".
  * url must be empty or start with http:// or https://.
  * No two rows may share a title (the link to questions.json would be
    ambiguous) or a source_id.
  * Every title cited in questions.json must have a row.

sources.csv does not need to be sorted, and source_id is not derived from the
title: it is a short, stable label chosen when the row is added, such as
NIST-AI-100-1.
"""
import argparse
import collections
import csv
import io
import json
import sys

# The header of sources.csv, in order. See README.md "Sources" for what each column means.
COLUMNS = ["source_id", "title", "collection", "publisher", "source_type", "published",
           "url", "access", "isc2_listed", "domains", "times_cited", "notes"]
# Columns that must be filled in on every row.
REQUIRED = ["source_id", "title", "publisher", "source_type", "access", "isc2_listed"]
# Allowed values of the source_type column.
SOURCE_TYPES = {"regulation", "standard", "government framework", "government guidance",
                "industry framework", "industry guidance", "specification", "knowledge base",
                "research paper", "book", "documentation", "article", "code of ethics", "tool"}
# Allowed values of the access column.
ACCESS = {"free", "paid", "free registration"}


def read_sources(path):
    """Read sources.csv into a list of rows.

    Input:  path (str) to the CSV file. Read as UTF-8; a leading byte-order
            mark is ignored.
    Output: list of dict, one per data row, mapping column name -> cell text
            (str, "" for an empty cell), in file order.

    Stops the script (exit status 1, with a message) if the header is not
    exactly COLUMNS in order, since every later step depends on those names.
    """
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            sys.exit(f"{path}: columns must be exactly: {','.join(COLUMNS)}\n  found: {reader.fieldnames}")
        return list(reader)


def write_sources(path, rows):
    """Write rows back to sources.csv, replacing the file.

    Inputs:
        path (str)          the file to write.
        rows (list of dict) rows as returned by read_sources, possibly with
                            updated domains and times_cited.
    Output: none returned. The file at path is overwritten: header row, then
    one line per row in the given order, UTF-8 with a byte-order mark, LF line
    endings, fields quoted only when needed.

    The whole file is built in memory first and then written in one go, so a
    problem while formatting cannot leave a half-written file behind.
    """
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(buf.getvalue())


def citations(bank):
    """Count, for each reference title, which domains cite it and how many questions do.

    Input:  bank (dict) the parsed questions.json.
    Output: a pair (doms, count):
              doms  - dict of title -> set of domain numbers (int) whose
                      questions cite it;
              count - collections.Counter of title -> number of questions that
                      cite it. A question citing the same title more than once
                      counts once.
            Titles that no question cites do not appear in either.
    """
    doms = collections.defaultdict(set)
    count = collections.Counter()
    for dom in bank["domains"]:
        for q in dom["questions"]:
            for title in {r["title"] for r in q["references"]}:
                doms[title].add(dom["domain"])
                count[title] += 1
    return doms, count


def main():
    """Read both files, check sources.csv, recount, and report or rewrite.

    Steps:
      1. Parse the options (--bank, --sources, --check).
      2. Read questions.json and sources.csv, and count citations per title.
      3. Check every row against the rules in the module docstring, and check
         that every cited title has a row.
      4. Recompute each row's domains and times_cited, counting how many rows
         changed ("out of date"), and note uncited rows not on ISC2's list.
      5. Print notes, errors and the summary.
      6. With --check, exit 1 if there were errors or stale counts. Without
         it, exit 1 on errors; otherwise write sources.csv.
    """
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", default="questions.json",
                    help="the question bank to count citations in (default: questions.json)")
    ap.add_argument("--sources", default="sources.csv",
                    help="the sources CSV to check and rewrite (default: sources.csv)")
    ap.add_argument("--check", action="store_true", help="report problems and exit 1 instead of rewriting")
    args = ap.parse_args()

    bank = json.load(open(args.bank, encoding="utf-8"))
    rows = read_sources(args.sources)
    doms, count = citations(bank)
    errors, notes = [], []

    # Check each row. i is the row's line number in the file (the header is line 1).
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

    # A question cites a title that has no row.
    for title in sorted(set(count) - set(seen_title)):
        errors.append(f"cited in questions.json but missing from sources.csv: {title}")

    # Recompute the two derived columns, counting rows whose values were stale.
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
