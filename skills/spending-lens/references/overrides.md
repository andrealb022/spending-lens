# Overrides file

The engine categorises most transactions with its merchant dictionary
(`data/merchants.toml`). What it can't place is listed under `uncategorised`
in the JSON output, grouped by merchant key. You decide those, write them to
an overrides file, and run the engine again. Keep the file next to the
exports so the next analysis reuses it.

```json
{
  "merchants": {
    "ASD TENNIS CLUB": "sport",
    "ROSSI MARIO": "housing"
  },
  "contains": [
    { "text": "MENSA AZIENDALE", "category": "restaurants" },
    { "text": "SATISPAY*PANIFICIO", "category": "groceries" }
  ],
  "internal": ["BONIFICO A FAVORE DI MARIO ROSSI CONTO DEPOSITO"],
  "custom_categories": {
    "kids": { "it": "Figli", "en": "Kids", "kind": "expense" }
  }
}
```

| Key | Meaning |
|---|---|
| `merchants` | Exact merchant key (as printed in `uncategorised[].merchant`) → category id |
| `contains` | Any description containing `text` (case ignored) → category id. Checked after `merchants`. |
| `internal` | Descriptions that are transfers between the person's own accounts: excluded from spending |
| `custom_categories` | New categories, when none of the built-in ones fits. `kind`: `expense`, `income` or `transfer` |

Category ids are listed in `category_ids` in the JSON output. Use
`other_income` for money in that is not salary, and leave genuinely unclear
items uncategorised rather than guessing. If an override uses an unknown id,
the engine reports it in `unknown_override_categories`.

## How to decide

- Use the merchant name and the example description. A brand you recognise is
  enough ("FERRARI ALBERTO PANIFICIO" → groceries).
- Transfers to a person are not spending categories by themselves. Ask the
  person only when the amount is large or recurring (rent, a babysitter).
- Never put names of private persons into a category name.
