#!/usr/bin/env python3
"""spending-lens: bank and app exports in, an offline HTML spending report out.

Usage:
  python3 lens.py EXPORT [EXPORT ...] --out report.html [--overrides overrides.json] [--lang it|en]
  python3 lens.py --profiles        # list supported banks and apps

Prints a JSON summary on stdout (totals, uncategorised merchants, warnings)
that the agent uses to finish the job. Standard library only, no network.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("spending-lens needs Python 3.11 or newer.")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import analyse  # noqa: E402
from readers import ReadError, load_profiles, read_file  # noqa: E402
from report import to_html  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="CSV or XLSX exports")
    ap.add_argument("--out", help="where to write the HTML report")
    ap.add_argument("--overrides", help="JSON file with your own category choices (references/overrides.md)")
    ap.add_argument("--lang", default="it", choices=["it", "en"])
    ap.add_argument("--profiles", action="store_true", help="list the supported export profiles")
    ap.add_argument("--children", action="store_true",
                    help="the person has children aged 5-18: list sport costs as possible 730 deductions")
    ap.add_argument("--full", action="store_true", help="include every transaction in the JSON output")
    args = ap.parse_args(argv)

    if args.profiles:
        profiles, _ = load_profiles()
        print(json.dumps([{"id": p["id"], "name": p["name"], "verified": p.get("verified", False),
                           "columns": p["signature"], "notes": p.get("notes", "")} for p in profiles],
                         indent=2, ensure_ascii=False))
        return 0
    if not args.files:
        ap.error("give at least one export file, or --profiles")

    results, errors = [], []
    for f in args.files:
        try:
            results.append(read_file(f))
        except (ReadError, OSError, KeyError, ValueError) as exc:
            errors.append(f"{Path(f).name}: {exc}")
    overrides = None
    if args.overrides and Path(args.overrides).exists():
        overrides = json.loads(Path(args.overrides).read_text(encoding="utf-8"))
    files = [{"path": r.path, "profile": r.profile, "profile_name": r.profile_name, "verified": r.verified,
              "rows": r.rows, "transactions": len(r.transactions), "skipped": r.skipped, "warnings": r.warnings,
              "balance_check": r.balance_check} for r in results]
    if not any(r.transactions for r in results):
        print(json.dumps({"error": "no transactions could be read", "files": files, "errors": errors},
                         indent=2, ensure_ascii=False))
        return 1

    analysis = analyse(results, overrides, args.lang, args.children)
    out = {
        "files": files,
        "errors": errors,
        "summary": {k: analysis["summary"][k] for k in ("period", "totals", "categories", "top_merchants")},
        "coverage": analysis["coverage"],
        "recurring": analysis["recurring"],
        "bank_costs": analysis["bank_costs"],
        "anomalies": analysis["anomalies"][:20],
        "deductions": [{k: v for k, v in d.items() if k != "items"} for d in analysis["deductions"]],
        "uncategorised": analysis["uncategorised"],
        "processing": analysis["processing"],
        "unknown_override_categories": analysis["unknown_override_categories"],
        "category_ids": sorted(analysis["summary"]["labels"]),
        "notes": ([] if args.children else
                  ["Sport costs are not listed as 730 deductions: they only count for children aged 5-18. "
                   "Ask, and re-run with --children if it applies."]),
    }
    if args.full:
        out["transactions"] = analysis["transactions"]
    if args.out:
        Path(args.out).write_text(to_html(analysis, files), encoding="utf-8")
        out["report"] = args.out
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
