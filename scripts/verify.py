"""Checks a Clay-written report against the prospect's own text.

Usage as a library:  from verify import verify; reasons = verify(report_dict, full_text)
Usage from the shell: python scripts/verify.py input/clay_export.csv
  (checks every PASS / non-low row and prints the result for each)

A report fails if any reason is returned. Content is never changed here.
"""
import csv
import json
import re
import sys

ALLOWED_FACTS = {f"F{i}" for i in range(1, 15)}
ALLOWED_PERCENTS = {"57"}  # the 57% from F13
BANNED = ["we ran", "we rebuilt", "we tested", "your list cost"]
DASHES = {chr(0x2014): "em dash", chr(0x2013): "en dash"}
FACT_KEYS = ("fact_ids", "facts", "fact_id", "fact", "source_ids", "sources")
REQUIRED = ["headline", "their_quote", "scenario_rows", "fixes", "tradeoff", "next_step"]

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', " ": " "})


def norm(s):
    """Lowercase, straighten curly quotes, collapse whitespace."""
    return re.sub(r"\s+", " ", str(s).translate(_QUOTES)).strip().lower()


def all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from all_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from all_strings(v)


def fact_ids(obj):
    """Every value under a fact-id key, anywhere in the report."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FACT_KEYS:
                vals = v if isinstance(v, list) else re.split(r"[\s,;]+", str(v))
                out += [str(x).strip() for x in vals if str(x).strip()]
            else:
                out += fact_ids(v)
    elif isinstance(obj, list):
        for v in obj:
            out += fact_ids(v)
    return out


def rows_forms(n):
    forms = {str(n), f"{n:,}"}
    if n % 1000 == 0:
        forms |= {f"{n // 1000}k", f"{n // 1000} k", f"{n // 1000},000"}
    return forms


def percent_in_text(num, text_n):
    pat = r"(?<![\d.])" + re.escape(num) + r"\s*(%|percent)"
    return re.search(pat, text_n) is not None


def verify(report, full_text):
    reasons = []
    text_n = norm(full_text or "")

    for f in REQUIRED:
        if report.get(f) in (None, "", []):
            reasons.append(f"missing field: {f}")

    if "their_context" in report:
        reasons.append("their_context still exists")

    alts = report.get("mentioned_alternatives") or []
    if not isinstance(alts, list):
        alts = [alts]
    for a in alts:
        if str(a).strip() and norm(a) not in text_n:
            reasons.append(f"mentioned_alternatives item not found in full_text: \"{a}\"")

    quote = report.get("their_quote")
    if quote and norm(quote) not in text_n:
        reasons.append(f"their_quote not found in full_text: \"{quote}\"")

    nums = report.get("their_numbers") or []
    if not isinstance(nums, list):
        nums = [nums]
    for n in nums:
        val = n.get("value") if isinstance(n, dict) else n
        if val is not None and str(val).strip() and norm(val) not in text_n:
            reasons.append(f"their_numbers value not found in full_text: \"{val}\"")

    rows = report.get("scenario_rows")
    if rows is not None:
        try:
            r = int(float(str(rows).replace(",", "")))
            if r != 1000 and not any(norm(f) in text_n for f in rows_forms(r)):
                reasons.append(f"scenario_rows {r} is not 1000 and not found in full_text")
        except ValueError:
            reasons.append(f"scenario_rows is not a number: \"{rows}\"")

    for fid in fact_ids(report):
        if fid.upper() not in ALLOWED_FACTS:
            reasons.append(f"fact id not in F1 to F14: \"{fid}\"")

    fixes = report.get("fixes")
    n_fixes = len(fixes) if isinstance(fixes, list) else 0
    if not 2 <= n_fixes <= 3:
        reasons.append(f"fixes has {n_fixes} items (needs 2 or 3)")

    texts = list(all_strings(report))
    for ch, name in DASHES.items():
        if any(ch in t for t in texts):
            reasons.append(f"contains an {name}")

    joined = norm(" ".join(texts))
    for phrase in BANNED:
        if phrase in joined:
            reasons.append(f"contains banned phrase \"{phrase}\"")

    seen = set()
    for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(%|percent)", joined):
        num = m.group(1)
        if num in seen or num in ALLOWED_PERCENTS:
            continue
        seen.add(num)
        if not percent_in_text(num, text_n):
            reasons.append(f"percent {num}% not in full_text")

    return reasons


def main(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            name = (row.get("first_name") or "").strip() or f"row {i}"
            if (row.get("verdict") or "").strip().upper() != "PASS" or (row.get("confidence") or "").strip().lower() == "low":
                continue
            try:
                rep = json.loads(row.get("report_content") or "")
                assert isinstance(rep, dict)
            except Exception:
                print(f"SKIP  {name} (row {i}): report_content is not valid JSON")
                continue
            reasons = verify(rep, row.get("full_text", ""))
            print(("PASS  " if not reasons else "FAIL  ") + f"{name} (row {i})" + ("" if not reasons else ": " + "; ".join(reasons)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "input/clay_export.csv")
