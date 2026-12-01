"""Categorise transactions and find subscriptions, bank costs, anomalies and
possible 730 deductions. Standard library only."""
from __future__ import annotations

import datetime as dt
import re
import statistics
import tomllib
from collections import defaultdict
from pathlib import Path

from readers import DATA, Transaction

PERIODS = [(7, "weekly"), (14, "every 2 weeks"), (30.44, "monthly"), (61, "every 2 months"),
           (91.3, "quarterly"), (182.6, "every 6 months"), (365.25, "yearly")]
BILLS = {"utilities", "housing", "telecom", "taxes", "insurance"}
PERIOD_IT = {"weekly": "settimanale", "every 2 weeks": "ogni 2 settimane", "monthly": "mensile",
             "every 2 months": "bimestrale", "quarterly": "trimestrale", "every 6 months": "semestrale",
             "yearly": "annuale"}
SENSITIVE = [
    re.compile(r"\b[A-Z]{2}\d{2}\s?(?:[A-Z0-9]{4}\s?){2,7}[A-Z0-9]{1,4}\b"),   # IBAN
    re.compile(r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", re.I),          # codice fiscale
    re.compile(r"\b(?:\d[ *-]?){12,19}\b"),                                     # card-like numbers
    re.compile(r"\b\d{8,}\b"),                                                  # long references
]
PREFIXES = re.compile(
    r"^(PAGAMENTO (TRAMITE |CON )?(POS|CARTA|CONTACTLESS)|PAG\.? ?POS|PAGAMENTO|OPERAZIONE CARTA|ACQUISTO( CARTA)?|"
    r"ADDEBITO (DIRETTO|SDD|SEPA|CARTA)|ADDEBITO|SDD|BONIFICO (DISPOSTO )?(A FAVORE DI|DA|A|ISTANTANEO)|BONIFICO|"
    r"DISPOSIZIONE DI PAGAMENTO|CARD PAYMENT|PAYMENT TO|PAYMENT FROM|TRANSFER TO|TRANSFER FROM|FEE ·|"
    r"MASTERCARD|VISA|MAESTRO|BANCOMAT|POS)\b[\s:\-·]*")
NOISE = re.compile(
    r"\b(CARTA|CARD|N\.?|NR\.?|OPERAZIONE|OP\.|DEL|ORE|DATA|RIF\.?|ID|CRO|TRN|EUR|EURO|ITA|IT|ITALY|"
    r"ITALIA|SPA|S\.P\.A\.?|SRL|S\.R\.L\.?|SNC|SAS)\b|\d+[.,:/\-]\d+([.,:/\-]\d+)?|\*+\d*|\d+|•+")


def load_categories():
    with (DATA / "merchants.toml").open("rb") as fh:
        data = tomllib.load(fh)
    with (DATA / "deductions.toml").open("rb") as fh:
        deductions = tomllib.load(fh)
    return data["category"], data["intermediaries"]["keywords"], deductions


def mask(text: str) -> str:
    for p in SENSITIVE:
        text = p.sub("•••", text)
    return text


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.upper()).strip()


def keyword_regex(keywords: list[str]) -> re.Pattern:
    parts = []
    for kw in keywords:
        kw = norm_text(kw)
        if kw.endswith("*"):
            parts.append(rf"(?<![A-Z0-9]){re.escape(kw[:-1])}")
        else:
            parts.append(rf"(?<![A-Z0-9]){re.escape(kw)}(?![A-Z0-9])")
    return re.compile("|".join(parts)) if parts else re.compile(r"(?!x)x")


def merchant_key(description: str) -> str:
    first = description.split(" · ")[0]
    if first.upper().startswith("FEE") and " · " in description:
        first = "FEE " + description.split(" · ")[1]
    s = norm_text(mask(first))
    for _ in range(2):
        s = PREFIXES.sub("", s).strip()
    s = NOISE.sub(" ", s)
    words = [w for w in re.split(r"[^A-Z0-9À-Ù&+'.]+", s) if len(w) > 1 or w in ("&",)]
    words = [w.strip(".") for w in words if w.strip(".")]
    return " ".join(words[:3]) or norm_text(first)[:30] or "?"


class Categoriser:
    def __init__(self, overrides: dict | None = None):
        self.categories, intermediaries, self.deductions = load_categories()
        self.by_id = {c["id"]: c for c in self.categories}
        for cid, spec in (overrides or {}).get("custom_categories", {}).items():
            self.by_id[cid] = {"id": cid, "kind": spec.get("kind", "expense"), "sign": "any",
                               "it": spec.get("it", cid), "en": spec.get("en", cid), "keywords": []}
        self.res = [(c, keyword_regex(c["keywords"])) for c in self.categories]
        self.intermediary = keyword_regex(intermediaries)
        o = overrides or {}
        self.merchant_over = {norm_text(k): v for k, v in o.get("merchants", {}).items()}
        self.contains_over = [(norm_text(r["text"]), r["category"]) for r in o.get("contains", [])]
        self.internal_over = [norm_text(x) for x in o.get("internal", [])]
        unknown = {v for v in list(self.merchant_over.values()) + [c for _, c in self.contains_over]
                   if v not in self.by_id and v not in ("uncategorized", "other_income")}
        self.unknown_override_categories = sorted(unknown)

    def categorise(self, tx: Transaction) -> tuple[str, str]:
        """Return (category id, how it was decided)."""
        text = norm_text(tx.description)
        key = merchant_key(tx.description)
        if any(x in text for x in self.internal_over):
            tx.internal = True
            return "transfers", "override"
        if key in self.merchant_over:
            return self.merchant_over[key], "override"
        for needle, cat in self.contains_over:
            if needle in text:
                return cat, "override"
        if tx.fee:
            return "bank_fees", "fee column"
        for cat, rx in self.res:
            sign_ok = cat["sign"] == "any" or (cat["sign"] == "out") == (tx.amount < 0) or \
                (cat["sign"] == "out" and cat["kind"] == "expense" and tx.amount > 0)
            if sign_ok and rx.search(text):
                if cat["kind"] in ("cash", "fee") and tx.amount > 0:
                    continue
                return cat["id"], "keyword"
        if tx.amount > 0:
            return "other_income", "sign"
        return "uncategorized", "none"


def kind_of(cat_id: str, cats: dict) -> str:
    if cat_id == "other_income":
        return "income"
    if cat_id == "uncategorized":
        return "expense"
    return cats.get(cat_id, {}).get("kind", "expense")


# ---------------------------------------------------------------- pipeline

def prepare(results: list, overrides: dict | None) -> tuple[list[dict], dict, Categoriser]:
    cat = Categoriser(overrides)
    info = {"duplicates_dropped": 0, "internal_matched": 0, "paypal_funding": 0}
    seen, txs = {}, []
    for i, res in enumerate(results):
        for t in res.transactions:
            key = (t.profile, t.date, t.amount, t.description)
            if seen.get(key, i) != i:          # same movement already read from another export
                info["duplicates_dropped"] += 1
                continue
            seen[key] = i
            txs.append(t)
    has_paypal = any(r.profile == "paypal" for r in results)
    rows = []
    for t in txs:
        cid, how = cat.categorise(t)
        if has_paypal and t.profile != "paypal" and t.amount < 0 and "PAYPAL" in norm_text(t.description):
            t.internal = True
            info["paypal_funding"] += 1
        kind = kind_of(cid, cat.by_id)
        if kind == "transfer":
            t.internal = True
        rows.append({"tx": t, "category": cid, "how": how, "kind": kind, "merchant": merchant_key(t.description)})
    # transfers between the analysed accounts: same amount out of one file and into another within 3 days
    if len({r["tx"].source for r in rows}) > 1:
        ins = [r for r in rows if r["tx"].amount > 0]
        used = set()
        for r in rows:
            t = r["tx"]
            if t.amount >= 0:
                continue
            match = next((i for i in ins if id(i) not in used and i["tx"].source != t.source
                          and abs(i["tx"].amount + t.amount) < 0.005 and abs((i["tx"].date - t.date).days) <= 3), None)
            if match:
                used.add(id(match))
                t.internal = match["tx"].internal = True
                r["category"] = match["category"] = "transfers"
                r["kind"] = match["kind"] = "transfer"
                info["internal_matched"] += 1
    return rows, info, cat


def spending_rows(rows):
    return [r for r in rows if not r["tx"].internal and r["kind"] in ("expense", "fee", "cash")]


def summarise(rows, cat: Categoriser, lang: str) -> dict:
    label = lambda cid: (cat.by_id.get(cid, {}).get(lang) or {"uncategorized": {"it": "Da classificare", "en": "Uncategorised"},  # noqa: E731
                                                              "other_income": {"it": "Altre entrate", "en": "Other income"},
                                                              "transfers": {"it": "Giroconti", "en": "Transfers"}}.get(cid, {}).get(lang, cid))
    dates = [r["tx"].date for r in rows]
    spend = spending_rows(rows)
    income = [r for r in rows if not r["tx"].internal and r["kind"] == "income"]
    months = sorted({d.strftime("%Y-%m") for d in dates})
    by_month = {m: {"expenses": 0.0, "income": 0.0, "by_category": defaultdict(float)} for m in months}
    by_cat = defaultdict(lambda: {"total": 0.0, "count": 0})
    by_merchant = defaultdict(lambda: {"total": 0.0, "count": 0, "category": None})
    for r in spend:
        m, amt = r["tx"].date.strftime("%Y-%m"), -r["tx"].amount
        by_month[m]["expenses"] += amt
        by_month[m]["by_category"][r["category"]] += amt
        by_cat[r["category"]]["total"] += amt
        by_cat[r["category"]]["count"] += 1
        bm = by_merchant[r["merchant"]]
        bm["total"] += amt
        bm["count"] += 1
        bm["category"] = r["category"]
    for r in income:
        by_month[r["tx"].date.strftime("%Y-%m")]["income"] += r["tx"].amount
    total_exp = sum(v["total"] for v in by_cat.values())
    total_inc = sum(r["tx"].amount for r in income)
    days = (max(dates) - min(dates)).days + 1 if dates else 0
    return {
        "period": {"from": min(dates).isoformat() if dates else None, "to": max(dates).isoformat() if dates else None,
                   "days": days, "months": len(months)},
        "totals": {"expenses": round(total_exp, 2), "income": round(total_inc, 2),
                   "net": round(total_inc - total_exp, 2),
                   "monthly_expenses": round(total_exp / max(days / 30.44, 1), 2)},
        "categories": sorted(({"id": k, "label": label(k), "total": round(v["total"], 2), "count": v["count"],
                               "share": round(v["total"] / total_exp, 4) if total_exp else 0}
                              for k, v in by_cat.items()), key=lambda c: -c["total"]),
        "months": [{"month": m, "expenses": round(v["expenses"], 2), "income": round(v["income"], 2),
                    "by_category": {k: round(x, 2) for k, x in v["by_category"].items()}} for m, v in by_month.items()],
        "top_merchants": sorted(({"merchant": k, "total": round(v["total"], 2), "count": v["count"],
                                  "category": label(v["category"])} for k, v in by_merchant.items()),
                                key=lambda x: -x["total"])[:15],
        "labels": {cid: label(cid) for cid in set(by_cat) | {"uncategorized", "other_income", "transfers"}
                   | set(cat.by_id)},
    }


def match_period(intervals: list[float]) -> tuple[float, str] | None:
    if not intervals:
        return None
    med = statistics.median(intervals)
    for days, name in PERIODS:
        tol = max(3.0, days * 0.18)
        if abs(med - days) <= tol and sum(abs(i - days) <= tol * 1.5 for i in intervals) >= max(1, len(intervals) * 0.7):
            return days, name
    return None


def find_recurring(rows, cat: Categoriser, end: dt.date, lang: str) -> list[dict]:
    groups = defaultdict(list)
    for r in spending_rows(rows):
        if r["kind"] == "cash" or r["tx"].amount >= 0:
            continue
        groups[r["merchant"]].append(r)
    out = []
    for merchant, rs in groups.items():
        rs.sort(key=lambda r: r["tx"].date)
        amounts = [-r["tx"].amount for r in rs]
        dates = [r["tx"].date for r in rs]
        known = cat.by_id.get(rs[-1]["category"], {}).get("subscription", False)
        intervals = [(b - a).days for a, b in zip(dates, dates[1:]) if (b - a).days > 0]
        period = match_period(intervals) if len(rs) >= 3 or (len(rs) == 2 and intervals and intervals[0] > 300) else None
        if period is None and not (known and len(rs) <= 2):
            continue
        med = statistics.median(amounts)
        bill = rs[-1]["category"] in BILLS
        if period and med > 0 and statistics.median(abs(a - med) for a in amounts) > (0.25 if bill else 0.08) * med:
            continue
        last = amounts[-1]
        if period:
            days, name = period
            per_year = {"weekly": 52, "every 2 weeks": 26, "monthly": 12, "every 2 months": 6, "quarterly": 4,
                        "every 6 months": 2, "yearly": 1}[name]
            next_date = dates[-1] + dt.timedelta(days=round(days))
            active = (end - dates[-1]).days <= days * 1.5
            confidence = "recurring"
        else:
            days, name, per_year, next_date, active, confidence = None, None, None, None, True, "possible"
        change = None
        old_idx = [i for i, a in enumerate(amounts[:-1]) if abs(a - last) > 0.009]
        trial = len(amounts) >= 2 and amounts[0] <= 1.0 and amounts[-1] >= 3.0
        if old_idx and not bill and not trial:
            i = old_idx[-1]
            if abs(last - amounts[i]) / amounts[i] > 0.01:
                change = {"from": round(amounts[i], 2), "to": round(last, 2),
                          "pct": round((last / amounts[i] - 1) * 100, 1), "since": dates[i + 1].isoformat()}
        out.append({
            "merchant": merchant, "description": mask(rs[-1]["tx"].description.split(" · ")[0])[:60],
            "category": rs[-1]["category"], "known_subscription": known, "confidence": confidence,
            "period": (PERIOD_IT.get(name, name) if lang == "it" else name) if name else None,
            "count": len(rs), "last_amount": round(last, 2), "first_date": dates[0].isoformat(),
            "last_date": dates[-1].isoformat(), "next_expected": next_date.isoformat() if next_date else None,
            "yearly_cost": round(last * per_year, 2) if per_year else None, "active": active,
            "price_change": change,
            "trial_converted": trial,
        })
    return sorted(out, key=lambda s: (s["confidence"] != "recurring", -(s["yearly_cost"] or s["last_amount"])))


FEE_TYPES = [
    ("bollo", r"BOLLO", {"it": "Imposta di bollo", "en": "Stamp duty"}),
    ("interest", r"INTERESS|COMPETENZE", {"it": "Interessi e competenze", "en": "Interest and charges"}),
    ("plan", r"CANONE|QUOTA ANNUA|SERVIZIO BASE|PIANO|PREMIUM|METAL|PLUS|N26 YOU", {"it": "Canoni", "en": "Account and card fees"}),
    ("fx", r"FX|CAMBIO|VALUTA|EXCHANGE", {"it": "Cambio valuta", "en": "Currency exchange"}),
    ("commission", r"COMM|FEE|SPESE", {"it": "Commissioni e spese", "en": "Commissions"}),
]


def bank_costs(rows, days: int, lang: str) -> dict:
    items = defaultdict(lambda: {"total": 0.0, "count": 0, "examples": []})
    for r in rows:
        if r["category"] != "bank_fees" or r["tx"].internal or r["tx"].amount >= 0:
            continue
        text = norm_text(r["tx"].description)
        ftype, _, flabel = next(((k, p, l) for k, p, l in FEE_TYPES if re.search(p, text)), FEE_TYPES[-1])
        it = items[ftype]
        it["label"] = flabel[lang] if lang in flabel else flabel["en"]
        it["total"] += -r["tx"].amount
        it["count"] += 1
        example = mask(r["tx"].description.split(" · ")[0])[:60]
        if len(it["examples"]) < 3 and example not in it["examples"]:
            it["examples"].append(example)
    total = sum(i["total"] for i in items.values())
    return {"total": round(total, 2), "yearly_estimate": round(total * 365.25 / days, 2) if days >= 28 else None,
            "items": sorted(({**v, "type": k, "total": round(v["total"], 2)} for k, v in items.items()),
                            key=lambda x: -x["total"])}


def anomalies(rows, recurring: list[dict], lang: str) -> list[dict]:
    t = lambda it, en: it if lang == "it" else en  # noqa: E731
    spend = [r for r in spending_rows(rows) if r["tx"].amount < 0]
    out = []
    recurring_keys = {s["merchant"] for s in recurring if s["confidence"] == "recurring"}
    by_m = defaultdict(list)
    for r in sorted(spend, key=lambda r: r["tx"].date):
        by_m[r["merchant"]].append(r)
    for m, rs in by_m.items():
        for a, b in zip(rs, rs[1:]):
            if a["tx"].amount == b["tx"].amount and 0 <= (b["tx"].date - a["tx"].date).days <= 2 and m not in recurring_keys \
                    and a["kind"] != "cash" and -a["tx"].amount >= 5:
                out.append({"type": "duplicate", "date": b["tx"].date.isoformat(), "amount": b["tx"].amount,
                            "description": mask(b["tx"].description)[:80],
                            "why": t(f"Stesso importo e stesso esercente del {a['tx'].date.strftime('%d/%m')}: possibile addebito doppio.",
                                     f"Same amount and merchant as on {a['tx'].date.isoformat()}: possible double charge.")})
        amounts = [-r["tx"].amount for r in rs]
        for i, r in enumerate(rs):
            history = amounts[:i]
            if len(history) >= 4:
                med = statistics.median(history)
                if amounts[i] >= 3 * med and amounts[i] - med >= 30:
                    out.append({"type": "unusual", "date": r["tx"].date.isoformat(), "amount": r["tx"].amount,
                                "description": mask(r["tx"].description)[:80],
                                "why": t(f"Molto più alto del solito per questo esercente (di solito {med:.2f} €).",
                                         f"Much higher than usual for this merchant (usually €{med:.2f}).")})
    all_out = sorted(-r["tx"].amount for r in spend)
    if len(all_out) >= 20:
        p95 = all_out[int(len(all_out) * 0.95)]
        for m, rs in by_m.items():
            r = rs[0]
            if len(rs) == 1 and -r["tx"].amount >= max(200, p95) and r["category"] not in ("housing", "taxes"):
                out.append({"type": "large_new", "date": r["tx"].date.isoformat(), "amount": r["tx"].amount,
                            "description": mask(r["tx"].description)[:80],
                            "why": t("Spesa grande verso un esercente mai visto prima nel periodo.",
                                     "Large payment to a merchant not seen before in this period.")})
    for r in spend:
        if r["tx"].currency and r["tx"].currency != "EUR" and not r["tx"].fee:
            out.append({"type": "foreign", "date": r["tx"].date.isoformat(), "amount": r["tx"].amount,
                        "description": mask(r["tx"].description)[:80],
                        "why": t(f"Pagamento in {r['tx'].currency}: controlla le commissioni di cambio.",
                                 f"Payment in {r['tx'].currency}: check exchange fees.")})
    return sorted(out, key=lambda a: a["date"], reverse=True)


def deductions(rows, cat: Categoriser, lang: str, children: bool = False) -> list[dict]:
    spec = cat.deductions
    groups = defaultdict(list)
    for r in spending_rows(rows):
        if r["tx"].amount >= 0:
            continue
        c = cat.by_id.get(r["category"], {})
        key = c.get("deduction")
        if c.get("public_transport") and re.search(r"ABBONAMENT|PASS\b|MENSILE|ANNUALE", norm_text(r["tx"].description)):
            key = "public_transport"
        if key == "sport" and not children:
            continue
        if key and key in spec:
            groups[(key, r["tx"].date.year)].append(r)
    out = []
    for (key, year), rs in sorted(groups.items(), key=lambda kv: (-kv[0][1], kv[0][0])):
        s = spec[key]
        out.append({"type": key, "year": year, "label": s.get(lang, s["en"]), "rule": s.get(f"rule_{lang}", s["rule_en"]),
                    "total": round(sum(-r["tx"].amount for r in rs), 2), "count": len(rs), "sources": s["sources"],
                    "items": [{"date": r["tx"].date.isoformat(), "amount": -r["tx"].amount,
                               "description": mask(r["tx"].description)[:70]} for r in rs[:200]]})
    return out


def uncategorised(rows, limit=40) -> list[dict]:
    groups = defaultdict(lambda: {"total": 0.0, "count": 0, "example": ""})
    for r in rows:
        if r["category"] in ("uncategorized", "other_income") and not r["tx"].internal:
            g = groups[r["merchant"]]
            g["total"] += r["tx"].amount
            g["count"] += 1
            g["example"] = g["example"] or mask(r["tx"].description)[:90]
            g["sign"] = "in" if r["tx"].amount > 0 else "out"
    return sorted(({"merchant": k, **{**v, "total": round(v["total"], 2)}} for k, v in groups.items()),
                  key=lambda g: -abs(g["total"]))[:limit]


def analyse(results: list, overrides: dict | None = None, lang: str = "it", children: bool = False) -> dict:
    rows, info, cat = prepare(results, overrides)
    if not rows:
        return {"error": "no transactions", "files": []}
    end = max(r["tx"].date for r in rows)
    summary = summarise(rows, cat, lang)
    recurring = find_recurring(rows, cat, end, lang)
    spend_count = len(spending_rows(rows))
    categorised = sum(1 for r in spending_rows(rows) if r["category"] != "uncategorized")
    return {
        "language": lang,
        "summary": summary,
        "coverage": {"spending_transactions": spend_count, "categorised": categorised,
                     "share": round(categorised / spend_count, 3) if spend_count else 1.0},
        "recurring": recurring,
        "bank_costs": bank_costs(rows, summary["period"]["days"], lang),
        "anomalies": anomalies(rows, recurring, lang),
        "deductions": deductions(rows, cat, lang, children),
        "children": children,
        "uncategorised": uncategorised(rows),
        "processing": info,
        "unknown_override_categories": cat.unknown_override_categories,
        "transactions": [{"date": r["tx"].date.isoformat(), "amount": r["tx"].amount, "currency": r["tx"].currency,
                          "description": mask(r["tx"].description)[:140], "merchant": r["merchant"],
                          "category": r["category"], "kind": r["kind"], "internal": r["tx"].internal,
                          "source": r["tx"].source} for r in sorted(rows, key=lambda r: r["tx"].date, reverse=True)],
    }
