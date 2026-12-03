"""Publishes one report sent from Clay through GitHub's repository_dispatch API.

Run by .github/workflows/publish-report.yml. Reads the event payload from
$GITHUB_EVENT_PATH (never prints it: Actions logs on a public repo are public).

Writes:
  data/{id}.json    the report, only if it passes verify.py
  status/{id}.json  {"status": "published" | "skipped" | "failed", "reasons": [...], "updated": ...}

id = the LinkedIn handle from linkedin_url, lowercased, anything other than a-z 0-9 - turned into "-".
Clay builds the same id with a formula, so it knows the link without waiting.
"""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from verify import verify  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))


def report_id(linkedin_url):
    m = re.search(r"/in/([^/?#]+)", linkedin_url or "")
    if not m:
        return None
    rid = re.sub(r"[^a-z0-9-]", "-", m.group(1).lower())
    return rid if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,80}", rid) else None


# Fallback only, used when Clay's report_content has no mentioned_alternatives field.
# Tight list of unambiguous tool names; the spelling from full_text is kept.
KNOWN_TOOLS = ["OpenClay", "n8n", "Claude Code", "Codex", "Bitscale", "Freckle", "Apollo", "Zapier",
               "ZoomInfo", "Lusha", "Cognism", "Persana", "Databar", "FullEnrich", "BetterContact",
               "Prospeo", "Findymail", "LeadMagic", "Wiza", "Amplemarket", "PhantomBuster", "Clearbit",
               "Unify", "Origami", "Airtable"]


def detect_alternatives(text):
    found = []
    for t in KNOWN_TOOLS:
        m = re.search(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", text or "", re.IGNORECASE)
        if m and m.group(0).lower() not in [f.lower() for f in found]:
            found.append(m.group(0))
    return found


def public_reason(r):
    # Keep the category, drop quoted content, so status files never repeat the prospect's text.
    return r.split(":")[0].split('"')[0].strip()


def write_status(rid, status, reasons):
    d = ROOT / "status"
    d.mkdir(exist_ok=True)
    (d / f"{rid}.json").write_text(json.dumps({
        "status": status,
        "reasons": [public_reason(r) for r in reasons],
        "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }, indent=2) + "\n", encoding="utf-8")


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    p = event.get("client_payload") or {}
    s = lambda k: str(p.get(k) or "").strip()  # noqa: E731

    rid = report_id(s("linkedin_url"))
    if not rid:
        print("FAILED: linkedin_url missing or has no /in/ handle")
        sys.exit(1)

    out = ROOT / "data" / f"{rid}.json"
    if s("verdict").upper() != "PASS" or s("confidence").lower() == "low":
        write_status(rid, "skipped", [f"verdict {s('verdict') or 'empty'}, confidence {s('confidence') or 'empty'}"])
        print(f"{rid}: skipped (verdict/confidence)")
        return

    rc = p.get("report_content")
    try:
        rep = rc if isinstance(rc, dict) else json.loads(str(rc or ""))
        if not isinstance(rep, dict):
            raise ValueError
    except Exception:
        write_status(rid, "skipped", ["report_content is not valid JSON"])
        print(f"{rid}: skipped (report_content not JSON)")
        return

    doc = dict(rep)
    doc.pop("their_context", None)  # no longer used anywhere
    if "mentioned_alternatives" not in doc:
        doc["mentioned_alternatives"] = detect_alternatives(s("full_text"))
    doc.update({"first_name": s("first_name"), "company": s("company_name"),
                "sender": CONFIG["sender"], "date": dt.date.today().isoformat()})

    reasons = verify(doc, s("full_text"))
    if reasons:
        write_status(rid, "failed", reasons)
        print(f"{rid}: failed verification: " + "; ".join(public_reason(r) for r in reasons))
        return

    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_status(rid, "published", [])
    print(f"{rid}: published")


if __name__ == "__main__":
    main()
