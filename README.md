# Clay vs Loopster reports

One personalized comparison page per prospect, hosted on GitHub Pages.

- Live site: https://wijdan-fraxngtm.github.io/clay-vs-loopster/
- A report: `https://wijdan-fraxngtm.github.io/clay-vs-loopster/?id={report_id}`
- Example: https://wijdan-fraxngtm.github.io/clay-vs-loopster/?id=example

## Publishing new reports next time

1. Export the table from Clay as CSV and save it as `input/clay_export.csv` (replace the old one).
2. Open this folder in Claude Code and say **"publish reports"**.

Claude will then:

1. Run `python scripts/build_reports.py build`. It keeps rows with verdict PASS and confidence not low, parses `report_content`, adds first_name, company, sender and today's date, and writes `data/{id}.json`.
2. Run `scripts/verify.py` on every report and drop any that fail, with the reason (quote or numbers not in the prospect's text, unknown fact ids, wrong number of fixes, dashes, banned phrases, unsupported percents).
3. Show you 3 passing reports and wait for your OK.
4. Commit and push `data/`, wait until a new report loads live, and run `python scripts/build_reports.py links` to write `output/report_links.csv` (linkedin_url, first_name, report_id, report_url) for import into Clay, matched on linkedin_url.

Before sending any link, confirm each person's current employer on their live LinkedIn profile. The page says "Prepared for {first_name} at {company}" using Clay's company_name.

## Files

| Path | What it is |
| --- | --- |
| `index.html` | The report page. Reads `?id=` and loads `data/{id}.json`. Booking link is in `CONFIG` at the top of the script. |
| `data/` | One JSON per published report. Public. |
| `scripts/verify.py` | Report checks. `python scripts/verify.py input/clay_export.csv` checks a whole export without writing anything. |
| `scripts/build_reports.py` | `build` and `links` commands. |
| `scripts/config.json` | Sender name and site base URL. |
| `input/` | Clay exports. Ignored by git, never published. |
| `output/` | Summaries, links CSV, and `manifest.csv` that keeps the same report id for the same LinkedIn URL across runs. Ignored by git. |

## Report ids

`first-last`, lowercase. The last name comes from a `last_name` column if the export has one, otherwise from the LinkedIn URL slug. Duplicates get `-2`, `-3`. The same LinkedIn URL keeps its id on later runs, so republishing updates the existing page.

## Removing a report

Delete `data/{id}.json`, commit and push. The link then shows "This report isn't ready yet."
