# Adding a bank or app profile

Files from any bank are read by the generic detector, which looks for a header
row with a date and an amount (or money-in / money-out) column. A profile is
only needed when the generic detector gets something wrong: an unusual column
name, a status that marks pending rows, or a fee column.

Profiles live in `data/profiles.toml`:

```toml
[[profile]]
id = "mybank"                       # lower case, used in reports
name = "My Bank"
verified = true                     # only if checked against a real export (see below)
signature = ["Data", "Importo", "Descrizione estesa"]   # all must be in the header row
date = ["Data", "Data valuta"]      # first one that parses wins
amount = "Importo"                  # one signed column…
# inflow = "Entrate"                # …or two columns (money in / money out)
# outflow = "Uscite"
description = ["Descrizione estesa", "Causale"]   # joined with " · "; the first one names the merchant
status = "Stato"                    # optional
skip_status = ["in attesa"]         # rows whose status contains one of these are skipped
# keep_status = ["completed"]       # or: keep only these
# fee = "Commissione"               # a separate fee column becomes its own transaction
# currency = "Divisa"
# kind = "Tipo"                     # bank-provided transaction type
# internal_kinds = ["giroconto"]    # types that are transfers, not spending
notes = "Where to export it and anything unusual."
sources = ["https://…"]             # where the layout was confirmed
```

## Verified means verified

Set `verified = true` only if the column layout was confirmed on a real
export: your own, or one documented in a public project or guide (link it in
`sources`). Otherwise leave it `false`. The report shows the difference.

## Test it

1. Add a synthetic file in the same layout to `tests/make_fixtures.py` (fake
   names and amounts only) and a test in `tests/test_lens.py`.
2. Run `python3 -m unittest discover -s tests`.
3. Never commit a real export, even an anonymised one.
