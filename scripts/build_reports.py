"""Turns a Clay export into report JSON files.

  python scripts/build_reports.py build   # input/clay_export.csv -> data/{id}.json (not committed)
  python scripts/build_reports.py links   # output/batch.json -> output/report_links.csv

build:
  - keeps rows where verdict is PASS and confidence is not low
  - parses report_content as JSON and uses it as written (no rewriting)
  - adds first_name, company, sender, date
  - runs verify.py; failing reports are not written
  - writes output/batch.json (this batch) and output/build_summary.txt
"""
import csv
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).parent))
from verify import verify  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "output"
INPUT = ROOT / "input" / "clay_export.csv"
MANIFEST = OUT / "manifest.csv"  # linkedin_url -> report_id, keeps ids stable across runs
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))


def slugify(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")


def last_name_from_linkedin(url, first_slug):
    """linkedin.com/in/jane-doe-4a1b2c -> 'doe' (drops trailing id parts with digits)."""
    try:
        path = urlparse(url.strip()).path
    except Exception:
        return ""
    m = re.search(r"/in/([^/?#]+)", path)
    if not m:
        return ""
    parts = slugify(unquote(m.group(1))).split("-")
    while parts and re.search(r"\d", parts[-1]):
        parts.pop()
    if parts and parts[0] == first_slug:
        parts = parts[1:]
    return "-".join(parts)


def load_manifest():
    if not MANIFEST.exists():
        return {}
    with open(MANIFEST, newline="", encoding="utf-8") as fh:
        return {r["linkedin_url"]: r["report_id"] for r in csv.DictReader(fh) if r.get("linkedin_url")}


def save_manifest(m):
    with open(MANIFEST, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["linkedin_url", "report_id"])
        for k, v in sorted(m.items()):
            w.writerow([k, v])


def build():
    if not INPUT.exists():
        sys.exit(f"No export found at {INPUT}")
    OUT.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    manifest = load_manifest()
    used = {p.stem for p in DATA.glob("*.json")} | {"example"}
    today = dt.date.today().isoformat()

    passed, skipped, failed = [], [], []
    with open(INPUT, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            first = (row.get("first_name") or "").strip()
            li = (row.get("linkedin_url") or "").strip()
            who = f"{first or '(no first name)'} (row {i}, {li or 'no linkedin_url'})"
            verdict = (row.get("verdict") or "").strip()
            conf = (row.get("confidence") or "").strip()

            if verdict.upper() != "PASS":
                skipped.append((who, f"verdict is {verdict or 'empty'}"))
                continue
            if conf.lower() == "low":
                skipped.append((who, "confidence is low"))
                continue
            try:
                rep = json.loads(row.get("report_content") or "")
                if not isinstance(rep, dict):
                    raise ValueError
            except Exception:
                skipped.append((who, "report_content is not valid JSON"))
                continue

            company = (row.get("company_name") or "").strip()
            doc = dict(rep)
            doc.update({"first_name": first, "company": company, "sender": CONFIG["sender"], "date": today})

            reasons = verify(doc, row.get("full_text", ""))
            if reasons:
                failed.append((who, "; ".join(reasons)))
                continue

            # id: reuse for the same person, otherwise first-last slug with -2, -3 if taken
            rid = manifest.get(li) if li else None
            if not rid:
                fs = slugify(first) or "report"
                last = slugify(row.get("last_name") or "") or last_name_from_linkedin(li, fs)
                base = f"{fs}-{last}" if last else fs
                rid, n = base, 2
                while rid in used:
                    rid, n = f"{base}-{n}", n + 1
                if li:
                    manifest[li] = rid
            used.add(rid)

            (DATA / f"{rid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            passed.append({"report_id": rid, "first_name": first, "company": company, "linkedin_url": li,
                           "report_url": f"{CONFIG['base_url']}?id={rid}"})

    save_manifest(manifest)
    (OUT / "batch.json").write_text(json.dumps({"date": today, "passed": passed,
                                                "skipped": skipped, "failed": failed}, indent=2), encoding="utf-8")

    lines = [f"Passed: {len(passed)}"] + [f"  {p['report_id']}  ({p['first_name']} at {p['company'] or 'no company'})" for p in passed]
    lines += [f"Skipped: {len(skipped)}"] + [f"  {w}: {r}" for w, r in skipped]
    lines += [f"Failed verification: {len(failed)}"] + [f"  {w}: {r}" for w, r in failed]
    summary = "\n".join(lines)
    (OUT / "build_summary.txt").write_text(summary + "\n", encoding="utf-8")
    print(summary)


def links():
    batch = json.loads((OUT / "batch.json").read_text(encoding="utf-8"))
    path = OUT / "report_links.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["linkedin_url", "first_name", "report_id", "report_url"])
        for p in batch["passed"]:
            w.writerow([p["linkedin_url"], p["first_name"], p["report_id"], p["report_url"]])
    print(f"Wrote {len(batch['passed'])} links to {path}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"build": build, "links": links}.get(cmd, lambda: sys.exit(__doc__))()
