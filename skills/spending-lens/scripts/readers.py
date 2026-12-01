"""Read bank and app exports (CSV, XLSX) into one list of transactions.

Standard library only. XLSX files are read directly from their XML parts.
Old binary .xls files are not supported: convert them first (see SKILL.md).
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import tomllib
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

DATA = Path(__file__).resolve().parent.parent / "data"
MONTHS_IT = {m: i for i, m in enumerate(
    ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
     "settembre", "ottobre", "novembre", "dicembre"], 1)}
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


@dataclass
class Transaction:
    date: dt.date
    amount: float               # negative = money out
    description: str
    source: str                 # file name
    profile: str                # profile id or "generic"
    currency: str = "EUR"
    kind: str = ""              # bank-provided type, if any
    balance: float | None = None
    internal: bool = False      # transfer between own accounts / funding
    fee: bool = False           # created from a separate fee column
    extra: dict = field(default_factory=dict)


@dataclass
class FileResult:
    path: str
    profile: str
    profile_name: str
    verified: bool
    rows: int = 0
    skipped: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    transactions: list = field(default_factory=list)
    balance_check: dict | None = None


class ReadError(Exception):
    pass


# ---------------------------------------------------------------- raw tables

def read_table(path: Path) -> list[list[str]]:
    suffix = path.suffix.lower()
    if suffix == ".xls":
        head = path.read_bytes()[:512].lower()
        if b"<html" in head or b"<table" in head:      # some banks ship HTML named .xls
            return read_html_table(path.read_text(encoding="utf-8", errors="replace"))
        if head.startswith(b"pk"):
            return read_xlsx(path)
        raise ReadError(f"{path.name}: old binary .xls is not supported. Convert it to .xlsx or .csv first.")
    if suffix in (".xlsx", ".xlsm"):
        return read_xlsx(path)
    return read_csv(path)


def decode(raw: bytes) -> str:
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def read_csv(path: Path) -> list[list[str]]:
    text = decode(path.read_bytes())
    sample = "\n".join(text.splitlines()[:50])
    counts = {d: sample.count(d) for d in (";", ",", "\t", "|")}
    delimiter = max(counts, key=counts.get)
    return [[c.strip() for c in row] for row in csv.reader(io.StringIO(text), delimiter=delimiter)]


def read_html_table(text: str) -> list[list[str]]:
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)
        rows.append([re.sub(r"<[^>]+>|&nbsp;", " ", c).strip() for c in cells])
    return rows


def col_index(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        date_styles = xlsx_date_styles(z, names)
        sheet = first_sheet(z, names)
        root = ET.fromstring(z.read(sheet))
    rows = []
    for row in root.iter(f"{{{NS['m']}}}row"):
        values: dict[int, str] = {}
        for c in row.findall("m:c", NS):
            ref, t, s = c.get("r"), c.get("t"), int(c.get("s", 0))
            v = c.find("m:v", NS)
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
            elif v is not None and v.text is not None:
                val = v.text
                if s in date_styles and t not in ("str", "b"):
                    try:
                        val = excel_date(float(val)).isoformat()
                    except (ValueError, OverflowError):
                        pass
            else:
                val = ""
            values[col_index(ref) if ref else len(values)] = val.strip()
        if values:
            rows.append([values.get(i, "") for i in range(max(values) + 1)])
    return rows


def first_sheet(z: zipfile.ZipFile, names: set) -> str:
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels}
    sheets = wb.findall("m:sheets/m:sheet", NS)
    preferred = [s for s in sheets if "moviment" in (s.get("name") or "").lower()] or sheets
    target = targets[preferred[0].get(f"{{{NS['r']}}}id")].lstrip("/")
    return target if target.startswith("xl/") else f"xl/{target}"


BUILTIN_DATE_FORMATS = set(range(14, 23)) | {45, 46, 47}


def xlsx_date_styles(z: zipfile.ZipFile, names: set) -> set:
    if "xl/styles.xml" not in names:
        return set()
    root = ET.fromstring(z.read("xl/styles.xml"))
    custom = {}
    for nf in root.findall("m:numFmts/m:numFmt", NS):
        code = (nf.get("formatCode") or "").lower()
        code = re.sub(r'"[^"]*"|\[[^\]]*\]', "", code)
        custom[int(nf.get("numFmtId"))] = bool(re.search(r"[dmy]", code)) and "h" not in code.replace("hh", "")
    out = set()
    for i, xf in enumerate(root.findall("m:cellXfs/m:xf", NS)):
        fid = int(xf.get("numFmtId", 0))
        if fid in BUILTIN_DATE_FORMATS or custom.get(fid):
            out.add(i)
    return out


def excel_date(serial: float) -> dt.date:
    return dt.date(1899, 12, 30) + dt.timedelta(days=int(serial))


# ---------------------------------------------------------------- values

def norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).replace("﻿", "")).strip().lower()


def parse_amount(value: str, decimal_comma: bool | None = None) -> float | None:
    s = str(value).strip().replace(" ", "").replace(" ", "")
    if not s or s in ("-", "—"):
        return None
    negative = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d,.\-+]", "", s)
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
    elif "," in s:
        dec = ","
        if decimal_comma is False and re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+", s):
            dec = "."
    elif "." in s:
        dec = "."
        if decimal_comma and re.fullmatch(r"[-+]?\d{1,3}(\.\d{3})+", s):
            dec = ","
    else:
        dec = "."
    thousands = "." if dec == "," else ","
    s = s.replace(thousands, "").replace(dec, ".")
    try:
        n = float(s)
    except ValueError:
        return None
    return -abs(n) if negative else n


DATE_PATTERNS = [
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})"), "ymd"),
    (re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})"), "xyz"),
]


def parse_date(value: str, order: str = "dmy") -> dt.date | None:
    s = str(value).strip()
    if not s or s == "-":
        return None
    for pattern, kind in DATE_PATTERNS:
        m = pattern.match(s)
        if m:
            a, b, c = (int(x) for x in m.groups())
            if kind == "ymd":
                y, mo, d = a, b, c
            else:
                y = c + 2000 if c < 100 else c
                d, mo = (a, b) if order == "dmy" else (b, a)
            try:
                return dt.date(y, mo, d)
            except ValueError:
                return None
    m = re.match(r"^(\d{1,2})\s+([a-zà-ù]+)\s+(\d{4})", s.lower())
    if m and m[2] in MONTHS_IT:
        return dt.date(int(m[3]), MONTHS_IT[m[2]], int(m[1]))
    if re.fullmatch(r"\d{5}(\.\d+)?", s):            # Excel serial stored as text
        return excel_date(float(s))
    return None


def detect_date_order(values: list[str]) -> tuple[str, bool]:
    """'dmy' or 'mdy' for a column of slash dates, and whether it was ambiguous."""
    first_big = second_big = False
    for v in values:
        m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{2,4}", str(v).strip())
        if m:
            first_big |= int(m[1]) > 12
            second_big |= int(m[2]) > 12
    if second_big and not first_big:
        return "mdy", False
    return "dmy", not first_big and any(re.match(r"^\d{1,2}/", str(v)) for v in values)


def detect_decimal_comma(values: list[str]) -> bool | None:
    comma = sum(bool(re.search(r",\d{1,2}$", str(v).strip())) for v in values)
    dot = sum(bool(re.search(r"\.\d{1,2}$", str(v).strip())) for v in values)
    if comma == dot == 0:
        return None
    return comma >= dot


# ---------------------------------------------------------------- profiles

def load_profiles() -> tuple[list[dict], dict]:
    with (DATA / "profiles.toml").open("rb") as fh:
        data = tomllib.load(fh)
    return data.get("profile", []), data["generic"]


def find_header(rows: list[list[str]], profiles: list[dict], generic: dict) -> tuple[int, dict | None]:
    for i, row in enumerate(rows[:60]):
        cells = {norm(c) for c in row if c}
        for p in profiles:
            if all(norm(s) in cells for s in p["signature"]):
                return i, p
    for i, row in enumerate(rows[:60]):
        cells = {norm(c) for c in row if c}
        has_date = any(s in cells for s in generic["date"])
        has_amount = any(s in cells for s in generic["amount"]) or (
            any(s in cells for s in generic["inflow"]) and any(s in cells for s in generic["outflow"]))
        if has_date and has_amount:
            return i, None
    raise ReadError("could not find a header row with a date and an amount column")


def generic_profile(header: list[str], generic: dict) -> dict:
    cells = [norm(c) for c in header]

    def pick(keys, many=False):
        found = [header[cells.index(k)] for k in keys if k in cells]
        return found if many else (found[0] if found else None)

    profile = {"id": "generic", "name": "Generic (auto-detected)", "verified": False,
               "date": pick(generic["date"], many=True)[:2], "description": [],
               "status": pick(generic["status"]), "currency": pick(generic["currency"]),
               "balance": pick(generic["balance"]), "skip_status": generic["skip_status"]}
    amount = pick(generic["amount"])
    inflow, outflow = pick(generic["inflow"]), pick(generic["outflow"])
    if inflow and outflow:
        profile.update(inflow=inflow, outflow=outflow)
    else:
        profile["amount"] = amount
    used = {profile.get(k) for k in ("amount", "inflow", "outflow", "status", "currency", "balance")}
    used |= set(profile["date"])
    descs = [h for h in pick(generic["description"], many=True) if h not in used]
    # keep the two most informative description columns, longest first
    profile["description"] = descs[:2]
    return profile


# ---------------------------------------------------------------- parsing

def read_file(path: str | Path) -> FileResult:
    path = Path(path)
    profiles, generic = load_profiles()
    rows = read_table(path)
    idx, profile = find_header(rows, profiles, generic)
    header = rows[idx]
    if profile is None:
        profile = generic_profile(header, generic)
    else:
        profile = {**profile, "balance": next((h for h in header if norm(h) in generic["balance"]), None)}
    cols = {norm(h): i for i, h in enumerate(header) if h}
    result = FileResult(str(path.name), profile["id"], profile["name"], profile.get("verified", False))

    def col(name):
        return cols.get(norm(name)) if name else None

    body = [r for r in rows[idx + 1:] if any(c.strip() for c in r)]
    get = lambda r, name: (r[col(name)] if col(name) is not None and col(name) < len(r) else "")  # noqa: E731
    date_cols = [d for d in profile["date"] if col(d) is not None]
    if not date_cols:
        raise ReadError(f"{path.name}: no date column")
    order, ambiguous = detect_date_order([get(r, date_cols[0]) for r in body])
    if ambiguous and profile["id"] in ("paypal", "generic"):
        result.warnings.append("dates like 01/02 are ambiguous; read as day/month")
    money_cols = [profile.get(k) for k in ("amount", "fallback_amount", "inflow", "outflow", "fee", "balance")]
    dec_comma = detect_decimal_comma([get(r, c) for r in body for c in money_cols if c])
    skip = [s.lower() for s in profile.get("skip_status", [])]
    keep = [s.lower() for s in profile.get("keep_status", [])]
    internal_kinds = [k.lower() for k in profile.get("internal_kinds", [])]

    for r in body:
        date = next((d for d in (parse_date(get(r, c), order) for c in date_cols) if d), None)
        if date is None:
            result.skipped["no date"] = result.skipped.get("no date", 0) + 1
            continue
        status = norm(get(r, profile.get("status")))
        if status and ((keep and status not in keep) or any(s in status for s in skip)):
            result.skipped[f"status {status}"] = result.skipped.get(f"status {status}", 0) + 1
            continue
        if profile.get("amount"):
            amount = parse_amount(get(r, profile["amount"]), dec_comma)
            if amount is None and profile.get("fallback_amount"):
                amount = parse_amount(get(r, profile["fallback_amount"]), dec_comma)
        else:
            inflow = parse_amount(get(r, profile["inflow"]), dec_comma)
            outflow = parse_amount(get(r, profile["outflow"]), dec_comma)
            amount = (abs(inflow) if inflow else 0.0) - (abs(outflow) if outflow else 0.0)
            if inflow is None and outflow is None:
                amount = None
        if amount is None or amount == 0:
            result.skipped["no amount"] = result.skipped.get("no amount", 0) + 1
            continue
        parts = [get(r, d) for d in profile["description"]]
        description = " · ".join(dict.fromkeys(p for p in parts if p)) or "(no description)"
        kind = get(r, profile.get("kind"))
        tx = Transaction(date, round(amount, 2), description, result.path, profile["id"],
                         currency=(get(r, profile.get("currency")) or "EUR").upper()[:3], kind=kind,
                         balance=parse_amount(get(r, profile.get("balance")), dec_comma))
        if internal_kinds and any(k in norm(kind) for k in internal_kinds):
            tx.internal = True
        result.transactions.append(tx)
        fee = parse_amount(get(r, profile.get("fee")), dec_comma) if profile.get("fee") else None
        if fee:
            tx.extra["fee"] = abs(fee)
            result.transactions.append(Transaction(date, -abs(round(fee, 2)), f"Fee · {description}",
                                                   result.path, profile["id"], currency=tx.currency, fee=True))
    result.rows = len(body)
    result.balance_check = check_balance(result.transactions)
    if not result.transactions:
        result.warnings.append("no transactions read")
    return result


def check_balance(txs: list[Transaction]) -> dict | None:
    """If the export has a running balance, check it against the amounts."""
    with_bal = [t for t in txs if t.balance is not None and not t.fee]
    if len(with_bal) < 3:
        return None
    ordered = sorted(with_bal, key=lambda t: t.date)
    if ordered[0].date == ordered[-1].date:
        return None
    # try both directions: exports list newest first or oldest first
    best = None
    for seq in (with_bal, list(reversed(with_bal))):
        diffs = sum(abs(round(seq[i].balance - seq[i - 1].balance - seq[i].amount + seq[i].extra.get("fee", 0), 2)) > 0.01
                    for i in range(1, len(seq)))
        if best is None or diffs < best:
            best = diffs
    return {"checked": len(with_bal) - 1, "mismatches": best, "ok": best == 0}
