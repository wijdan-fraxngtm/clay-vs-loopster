# Clay vs Loopster reports

One personalized comparison page per prospect, hosted on GitHub Pages.

- Live site: https://wijdan-fraxngtm.github.io/clay-vs-loopster/
- A report: `https://wijdan-fraxngtm.github.io/clay-vs-loopster/?id={report_id}`
- Example: https://wijdan-fraxngtm.github.io/clay-vs-loopster/?id=example

## Publishing from Clay (HTTP API column)

Each Clay row calls GitHub's `repository_dispatch` API. The workflow `.github/workflows/publish-report.yml` runs `scripts/publish_one.py`, which checks the row with `scripts/verify.py` and publishes it if it passes. Passing reports go live with no review step, usually within a minute.

- **Method:** POST
- **URL:** `https://api.github.com/repos/wijdan-fraxngtm/clay-vs-loopster/dispatches`
- **Headers:** `Authorization: Bearer <fine-grained token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`
- **Body:** `{"event_type": "publish-report", "client_payload": {first_name, company_name, linkedin_url, full_text, verdict, confidence, report_content}}`
- **Success:** HTTP 204 with an empty body.
- **Token:** fine-grained personal access token, only this repo, permission Contents: Read and write.
- **Report id:** the LinkedIn handle from linkedin_url, lowercased, with anything other than a to z, 0 to 9 and "-" turned into "-".
- **Report link:** `https://wijdan-fraxngtm.github.io/clay-vs-loopster/?id={id}`
- **Status:** `https://wijdan-fraxngtm.github.io/clay-vs-loopster/status/{id}.json` returns `published`, `skipped` or `failed` with reasons.

## Publishing from a CSV export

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
