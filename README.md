# AI Security Practice Question Bank

Practice questions for the ISC2 AI Security pilot exam, organized by the six published exam domains and their objectives.

> Unofficial. Written from ISC2's published pilot exam outline. Not affiliated with or endorsed by ISC2, and not actual exam questions.

The real pilot exam has 160 multiple-choice items and a 3-hour limit (ISC2 AI Security Pilot Exam Outline, effective 26 October 2026).

## Status

All six domains are complete: 1,500 questions (1,122 multiple choice, 378 true/false). Each question has an explanation, references and a difficulty rating (339 easy, 758 medium, 403 hard). Version 0.4.0.

| Domain | Name | Exam weight | Questions |
|---|---|---|---|
| 1 | Artificial Intelligence (AI) Concepts and Security Fundamentals | 10% | 250 |
| 2 | AI Governance, Ethics, Risk, and Compliance | 17% | 250 |
| 3 | AI Data Management, Privacy, and Model Security | 19% | 250 |
| 4 | Secure AI Architecture, Engineering, and IAM | 18% | 250 |
| 5 | Secure AI Operations and Incident Response | 19% | 250 |
| 6 | AI Threats, Testing, and Lifecycle Management | 17% | 250 |

Questions 1-50 in each domain are the original set. Questions 51-250 were added in 0.4.0:

- They cover every sub-topic bullet in the official outline at least four times.
- They lean harder than the original set: 20% easy, 50% medium, 30% hard.
- Each one was checked by a second, independent reviewer.

Standards and regulations change, so some questions date from a particular edition:

- **EU AI Act:** questions reflect the text as amended by the Digital Omnibus on AI (Regulation (EU) 2026/1744, in force 27 July 2026). It moved the stand-alone high-risk deadline to 2 December 2027 and softened the Article 4 AI literacy duty.
- **OWASP Top 10 for LLM Applications:** questions 51 onward use the 2026 edition (published 27 October 2026), which renumbers several entries; for example, Excessive Agency is now LLM03. Older questions cite the 2025 edition. When a question names an entry by number, it includes the year.
- **Model Context Protocol (MCP):** new questions use revision 2026-07-28, which made the protocol stateless.
- **MITRE ATLAS:** questions use the names and IDs in release v2026.11, which renamed and restructured several techniques. Where an ID changed, the reference notes the old one, for example AML.T0137.002 Invert AI Model (formerly AML.T0024.001).

## Sources

References point mainly to free sources:

- **NIST:** the AI RMF and its Generative AI Profile, AI 100-2e2025, AI 100-4, CSF 2.0, and SP 800-53r5, 800-61r3, 800-63-4, 800-88r2, 800-161r1, 800-207, 800-218A and others.
- **EU law:** the EU AI Act and GDPR on EUR-Lex.
- **OWASP:** the Top 10 for LLM Applications, the Top 10 for Agentic Applications 2026, Agentic AI Threats and Mitigations, the GenAI Red Teaming Guide, the Non-Human Identities Top 10, and CycloneDX.
- **Threat knowledge and guidance:** MITRE ATLAS, and CISA/NCSC/NSA joint guidance.
- **Specifications:** the MCP and A2A specifications and IETF OAuth RFCs.
- **Research:** key research papers.

ISO/IEC 42001 is paid, so its references give only the clause number and the ISO catalogue page.

`sources.csv` lists every source the questions cite: one row per distinct `references[].title` in `questions.json`, matched on the exact title. It also lists ISC2's suggested references for the pilot exam (20 books, plus the ISC2 Code of Ethics and Code of Professional Conduct) as study pointers, even where no question cites them. Columns:

| Column | Meaning |
|---|---|
| `source_id` | Short stable ID, e.g. `NIST-AI-100-1` |
| `title` | Exact title used in `questions.json` (the join key) |
| `collection` | Parent document or framework, e.g. `OWASP Top 10 for LLM Applications 2026` |
| `publisher` | Organization, or authors for papers and books |
| `source_type` | regulation, standard, government framework, government guidance, industry framework, industry guidance, specification, knowledge base, research paper, book, documentation, article, code of ethics or tool |
| `published` | Year or year-month of the cited version |
| `url` | Link (empty for print books) |
| `access` | `free`, `paid` or `free registration` |
| `isc2_listed` | `yes` if it is on ISC2's suggested reference list for the pilot exam |
| `domains` | Domains whose questions cite it (filled in by `tools/build_sources.py`) |
| `times_cited` | Number of questions citing it (filled in by `tools/build_sources.py`) |
| `notes` | Version notes, alternate download links, renamed entries |

## Files

- `questions.json`: the question bank
- `sources.csv`: every cited source, plus ISC2's suggested references (see [Sources](#sources))
- `index.html`: the quiz page, which loads `questions.json`
- `results.template.json`: an empty progress file (see [Tracking your progress](#tracking-your-progress))
- `tools/validate.py` and `tools/build_sources.py`: Python scripts for editors of the bank that check `questions.json` and keep `sources.csv` up to date. The quiz page doesn't use them. See [Maintenance scripts](#maintenance-scripts-tools)
- `.gitignore`: keeps your personal `results.json` and working drafts out of the repo

## Running it

**GitHub Pages:** in the repo, go to Settings → Pages, set Source to "Deploy from a branch", pick `main` and `/ (root)`, and save. The quiz will be at `https://<username>.github.io/<repo>/`.

**Locally:** browsers block a page opened from disk from reading `questions.json`, so either serve the folder:

```
python3 -m http.server
```

and open http://localhost:8000, or open `index.html` directly and choose `questions.json` with the file picker it shows.

## Quiz features

- Quiz builder: tick any mix of domains and set how many questions to draw from each, or spread a total evenly across them
- Narrow each domain to specific objectives, and filter by question type (multiple choice or true/false) and difficulty (easy, medium, hard)
- "Copy link to this quiz" saves the setup in the URL (for example `#d=1:20,2:10`), so you can bookmark or share a quiz; the page also remembers your last setup
- Results show your score by domain, difficulty and objective, with buttons to retry missed questions or take a fresh draw with the same setup
- **Mock exam mode** under exam conditions: a countdown timer, one question at a time, no skipping, no going back, and no feedback until the end. Questions are drawn evenly across domains. The time limit defaults to the real pilot exam's pace (160 questions in 3 hours, about 68 seconds each) and can be changed. Progress is saved in the browser, so a refresh doesn't lose the exam, but the clock keeps running. Results show score, time used, breakdowns by domain and objective, and a full review with explanations and references.
- Shuffled question order and answer choices (both optional)
- Instant feedback with an explanation and linked references after each answer
- Score by objective at the end, with a review of missed questions
- Missed questions are remembered in your browser, so you can drill only those
- Keyboard: A–D or 1–4 (T/F for true/false) to answer, Enter for the next question
- **Progress tab:** totals across every quiz and exam you've finished, accuracy by domain and difficulty, your weakest objectives (with a button to build a quiz on them) and a list of recent attempts

## Difficulty levels

Each question has a `difficulty` of `easy`, `medium` or `hard`. These are judgment calls:

- **Easy:** recall of one definition or fact; the wrong options are clearly different concepts.
- **Medium:** apply a concept to a scenario, or tell apart two or three related ideas.
- **Hard:** fine distinctions between close options, specific clause or article details, or several plausible answers where only one is the *best*.

Wrong options are written to be believable, and the correct answer is not given away by length: it is the longest option about a quarter of the time, as you'd expect by chance.

## Tracking your progress

The page can't write files to your computer on its own, so progress works in two layers:

1. **Automatic, in your browser.** Every finished practice quiz or mock exam is saved in the browser's local storage as one summary record. Nothing is sent anywhere. Clearing site data or switching browsers or computers loses it, which is what the file is for.
2. **Your `results.json` file.** On the **Progress** tab (or the link under any results screen), choose **Download results.json** to save everything to a file. Choose **Load results.json** to bring it back on another browser or computer. Loading *merges*: attempts already in the browser are kept, and duplicates (same `id`) are skipped, so you can load the same file twice safely.

Suggested routine: keep one file (for example `Documents/aisec/results.json`), download a fresh copy after each study session and overwrite the old one, and load it when you start on a new device. `results.template.json` is the empty starting point if you want to see the shape of the file. Don't commit your `results.json` to a public repo; the included `.gitignore` already ignores that name.

### results.json format

```json
{
  "format": "aisec-qbank-results",
  "version": 1,
  "exported": "2026-11-15T17:42:10.512Z",
  "bank_version": "0.3.0",
  "attempts": [
    {
      "id": "2026-11-15T17:20:03.118Z-k3x9",
      "date": "2026-11-15T17:41:55.904Z",
      "mode": "practice",
      "bank_version": "0.3.0",
      "questions": 25,
      "answered": 25,
      "correct": 19,
      "score_pct": 76,
      "duration_sec": 1312,
      "time_limit_sec": null,
      "timed_out": false,
      "setup": "d=2%3A10%2C3%3A15&lv=medium%2Bhard",
      "by_domain":     { "2": { "correct": 8, "total": 10 }, "3": { "correct": 11, "total": 15 } },
      "by_objective":  { "2.1": { "correct": 2, "total": 2 }, "3.4": { "correct": 1, "total": 3 } },
      "by_difficulty": { "medium": { "correct": 13, "total": 16 }, "hard": { "correct": 6, "total": 9 } },
      "by_type":       { "multiple_choice": { "correct": 14, "total": 19 }, "true_false": { "correct": 5, "total": 6 } }
    }
  ],
  "missed": ["1-12", "3-40", "6-25"]
}
```

- One record per finished quiz or exam. Records hold aggregates only (counts by domain, objective, difficulty and type), not your individual answers.
- `mode` is `practice` or `exam`. `score_pct` is `correct` out of the questions answered for practice (you can end a quiz early), and out of all questions for a mock exam, where unanswered questions count as wrong.
- `by_objective` in the example is shortened; real records list every objective that came up.
- `time_limit_sec` and `timed_out` apply to mock exams. `setup` is the quiz configuration in the same form as a "Copy link" URL (for exams, `n=<questions>&m=<minutes>`).
- `missed` is the list of question IDs (`<domain>-<number>`) you most recently got wrong, which powers "Only questions I've missed". Loading a file adds these to the browser's list.
- `bank_version` records which version of `questions.json` you were tested on, since questions can be edited between versions.

## JSON format

```json
{
  "title": "...",
  "domains": [
    {
      "domain": 1,
      "name": "Artificial Intelligence (AI) Concepts and Security Fundamentals",
      "objectives": { "1.1": "AI concepts and security fundamentals" },
      "questions": [
        {
          "number": 1,
          "objective": "1.1",
          "type": "multiple_choice",
          "difficulty": "medium",
          "question": "...",
          "options": ["...", "...", "...", "..."],
          "answer": "exact text of the correct option",
          "explanation": "...",
          "references": [
            {
              "title": "NIST AI 100-2e2025, Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations",
              "url": "https://doi.org/10.6028/NIST.AI.100-2e2025",
              "section": "2.2 Evasion Attacks and Mitigations",
              "page": "11"
            }
          ]
        }
      ]
    }
  ]
}
```

- `type` is `multiple_choice` (four options) or `true_false` (options are always `["True", "False"]`).
- `difficulty` is `easy`, `medium` or `hard`. Questions without it are treated as `medium`.
- `answer` must exactly match one of the `options`.
- `references` is a list of one or more sources. `url` is `null` for a print-only book. `section` says where to look. `page` is a string (it can be a range like `"61-66"`) or `null` for web pages. Page numbers are the printed page numbers in the source document, not the PDF viewer's page count.
- `number` restarts at 1 in each domain. A question's stable ID is `<domain>-<number>`, which the page uses to remember missed questions, so avoid renumbering existing questions.

To add a domain, fill in its `questions` array. The page picks it up automatically.

## Adding questions

1. Append the question to its domain's `questions` array, using the next unused `number`. Never renumber or reuse an ID, because saved progress refers to questions by `<domain>-<number>`.
2. Cite sources whose `title` already appears in `sources.csv`. For a new source, add a row first: fill in every column except `domains` and `times_cited`.
3. Keep the text plain ASCII (straight quotes, `-` rather than dashes), as in the rest of the file.
4. Run the two maintenance scripts (described below) from the repo root, and fix anything they report:

```
python -I tools/validate.py          # proofread questions.json
python -I tools/build_sources.py     # recount domains/times_cited in sources.csv
```

## Maintenance scripts (`tools/`)

The website doesn't need these. It is only `index.html` reading `questions.json`, and someone taking a quiz needs nothing installed. The scripts are for whoever edits the questions. They catch mistakes the page would show without complaint, such as an answer that isn't one of the options.

**Requirements:** Python 3 (tested with 3.12), using only the standard library, so there is nothing to `pip install`. Run them from the repo root. The `-I` flag (isolated mode) is a precaution, not a requirement.

Each script explains itself in full at the top of the file, and `--help` prints the same text: every input, output, option and rule.

### `tools/validate.py`: proofread the question bank

It reads every question and lists what is broken (**errors**) or worth a second look (**warnings**). It never changes any file.

Errors (the run fails):

- a question is missing a field, has an extra one, or has a value outside the allowed set (for example, a `difficulty` other than easy, medium or hard)
- `answer` doesn't exactly match one of the `options`
- a multiple-choice question doesn't have four different options, or uses "all of the above" style options; a true/false question's options aren't exactly `["True", "False"]`
- the text isn't plain ASCII
- a reference is missing a field, or its `title` has no row in `sources.csv`
- two questions in a domain share a `number`

Warnings:

- two questions read alike (likely near-duplicates)
- the correct answer is much longer than the other options, which gives it away
- across a domain, the correct answer sits in one letter position more than 30% or less than 20% of the time, or is the longest option more than 35% of the time, or true/false answers are outside 40-60% True
- an explanation under 120 characters, a page value that doesn't look like a page number, a reference URL that differs from its `sources.csv` row, or numbers that don't run 1..N in order

| Option | What it does |
|---|---|
| *(none)* | Check `questions.json` |
| `--check-urls` | Also visit every URL in `sources.csv` and list any that don't load. ISO, EUR-Lex and HHS block scripts, and atlas.mitre.org answers scripts with 404, so check those by hand in a browser. |
| `--new-from N` | Also run the balance checks on just the questions numbered N and up in each domain |
| `--no-dups` | Skip the near-duplicate scan, the slowest check |
| `--bank`, `--sources` | Use different files than `questions.json` and `sources.csv` |
| `--draft FILE --domain N` | Draft mode: check a separate file of new questions (no `number` yet) before adding them, including near-duplicates against the bank. This is how questions 51-250 were written. |
| `--extra-sources`, `--outline`, `--targets`, `--final` | Draft-mode extras: CSVs of new sources, the exam-outline sub-topics each draft must name, the planned question counts, and treating any shortfall as an error. The default outline and targets files live in `_drafts/`, which isn't in the repo; without them, those checks are skipped. |

**Output:** a summary line (question counts by domain, type and difficulty), then one line per `warning:` and `ERROR:` (each starting with the question ID, such as `3-47`), then `N errors, M warnings`. It exits with status 1 if there are any errors, and 0 otherwise, so it can gate a commit hook or CI job.

### `tools/build_sources.py`: keep `sources.csv` in step

`sources.csv` has one row per source, linked to questions by exact `title`. Its `domains` and `times_cited` columns are counts taken from `questions.json`, and they go out of date whenever questions change. This script recounts them and rewrites the file. Only those two columns change, and the row order is kept.

It also reports, as errors:

- a title cited in `questions.json` with no row
- an empty required column
- a `source_type` or `access` value that isn't in the allowed list
- `isc2_listed` other than yes or no
- a bad URL
- a duplicate title or `source_id`

When there are errors it doesn't write the file. As a `note:`, it lists rows no question cites that aren't on ISC2's list, which are usually leftovers you can delete.

| Command | What it does |
|---|---|
| `python -I tools/build_sources.py` | Recount, then rewrite `sources.csv` (UTF-8 with BOM, LF line endings) |
| `python -I tools/build_sources.py --check` | Report only. Exits 1 if there are errors or any count is out of date, so it can gate a commit. |
