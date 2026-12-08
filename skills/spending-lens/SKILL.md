---
name: spending-lens
description: Analyses bank and payment-app exports (CSV, Excel) into an offline HTML report - spending by category, subscriptions, bank costs, anomalies, possible Italian 730 deductions.
license: MIT
compatibility: Requires Python 3.11+ (standard library only, no network access).
---

# Spending Lens

Turn the movements exported from a bank or payment app into one offline HTML
report: where the money goes, every recurring payment (with price increases),
what the bank costs, what looks wrong, and which payments might be deductible
in the Italian 730 return.

Use it when someone shares a bank or app export (CSV, XLSX) or asks things
like "where does my money go?", "which subscriptions am I paying for?", "how
much does my bank cost me?".

## What you work with

- `scripts/lens.py`: the engine (Python 3.11+, standard library only, no
  network). Run it from this skill's folder.
- `data/profiles.toml`: export layouts. Verified profiles: Fineco, Revolut,
  N26 (current and older), Banco BPM YouWeb, PayPal (English headers). Any
  other CSV/XLSX goes through the generic detector.
- `data/merchants.toml`: the category dictionary (Italian merchants first).
- `references/overrides.md`: **read it before categorising leftovers.**
- `references/adding-a-bank.md`: only if someone wants to add a bank.

## Workflow

### 1. Get the exports

Ask for the movements export, not the PDF statement: CSV or Excel from the
bank's web app, ideally 3 to 12 months. Several files are fine (two banks,
Revolut, PayPal): pass them together, the engine merges them, drops
duplicates from overlapping periods and recognises transfers between them.

- An old binary `.xls` must be converted first. Try
  `soffice --headless --convert-to xlsx FILE.xls`, or Python with `xlrd` or
  `pandas` if available; otherwise ask the person to re-export as CSV/XLSX.
- PDF statements are not supported. Say so and ask for the export.
- Never send the files anywhere and never paste full transaction lists into
  the chat.

### 2. Run the engine

```bash
python3 scripts/lens.py EXPORT1 [EXPORT2 ...] --out report.html --lang it
```

Use `--lang en` if the person writes in English. Add `--children` only if they
have children aged 5 to 18 (sport costs then count as possible 730
deductions). Ask once if sport spending appears in the result.

The JSON on stdout has: `files` (profile used, rows read and skipped,
balance check), `summary`, `coverage`, `recurring`, `bank_costs`,
`anomalies`, `deductions`, `uncategorised`, `notes`, `errors`.

### 3. Check the reading

- For each file, look at `profile` and `skipped`. If a file came through the
  `generic` profile, sanity-check the totals with the person ("about 1,600 €
  out per month: does that sound right?").
- `balance_check.ok: false` means the running balance in the file does not
  add up with the amounts read: tell the person and check the file before
  presenting numbers.
- Warnings about ambiguous dates (01/02) mean day/month was assumed.

### 4. Categorise the leftovers

If `coverage.share` is below 0.95, go through `uncategorised` (largest first)
and write an overrides file as described in `references/overrides.md`. Decide
what you can from the merchant name. Ask the person only about large or
recurring items you can't place, in one message. Run the engine again with
`--overrides overrides.json`. Don't ask about small one-off amounts.

### 5. Present the result

Deliver `report.html` (it opens in any browser, works offline) and lead with
the three to five things that matter most, for example:

- the monthly average and the biggest category;
- recurring payments, with the yearly total and any price increase or trial
  that turned paid;
- bank costs per year, if they are more than a few euros;
- anomalies worth checking (possible double charges first);
- possible 730 deductions, always as **candidates to verify**.

Never present a deduction as certain. Never give investment or tax advice
beyond pointing to the rule and its source.

## Rules of thumb

- Spending excludes transfers between the person's own accounts and top-ups.
- PayPal: when both the bank and the PayPal export are given, the bank lines
  that fund PayPal are treated as transfers, and the real merchants come from
  the PayPal file.
- If the person's bank has no profile and the generic reading looks wrong,
  offer to add a profile (`references/adding-a-bank.md`), using a synthetic
  file for tests. Never commit or share a real export.
