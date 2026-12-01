"""Tests for spending-lens. Run from the repo root: python3 -m unittest discover -s tests"""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "spending-lens" / "scripts"
FIX = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(SCRIPTS))
import analyze  # noqa: E402
import readers  # noqa: E402

D = dt.date


def run(*files, extra=()):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "r.html"
        res = subprocess.run([sys.executable, str(SCRIPTS / "lens.py"), *map(str, files), "--out", str(out), *extra],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        return json.loads(res.stdout), out.read_text(encoding="utf-8")


class Values(unittest.TestCase):
    def test_amounts(self):
        cases = [("1.234,56", True, 1234.56), ("-12,50", None, -12.5), ("12,50 €", None, 12.5),
                 ("1,234.56", False, 1234.56), ("-12.5", None, -12.5), ("1.234", True, 1234.0),
                 ("1,234", False, 1234.0), ("(5,00)", True, -5.0), ("", None, None), ("-", None, None)]
        for raw, dec, expected in cases:
            self.assertEqual(readers.parse_amount(raw, dec), expected, raw)

    def test_dates(self):
        self.assertEqual(readers.parse_date("15/10/2026"), D(2026, 10, 15))
        self.assertEqual(readers.parse_date("10/15/2026", "mdy"), D(2026, 10, 15))
        self.assertEqual(readers.parse_date("2026-10-15 08:00:01"), D(2026, 10, 15))
        self.assertEqual(readers.parse_date("15 ottobre 2026"), D(2026, 10, 15))
        self.assertEqual(readers.parse_date("15.10.26"), D(2026, 10, 15))
        self.assertIsNone(readers.parse_date("-"))

    def test_date_order_detection(self):
        self.assertEqual(readers.detect_date_order(["13/01/2026", "02/01/2026"]), ("dmy", False))
        self.assertEqual(readers.detect_date_order(["01/13/2026", "01/02/2026"]), ("mdy", False))
        self.assertEqual(readers.detect_date_order(["01/02/2026"])[1], True)


class Profiles(unittest.TestCase):
    def read(self, name):
        return readers.read_file(FIX / name)

    def test_fineco_xlsx(self):
        r = self.read("fineco.xlsx")
        self.assertEqual(r.profile, "fineco")
        self.assertTrue(r.verified)
        self.assertEqual(r.skipped, {"status autorizzato": 1})
        rent = [t for t in r.transactions if "AFFITTO" in t.description]
        self.assertEqual(len(rent), 6)
        self.assertTrue(all(t.amount == -650 for t in rent))
        self.assertTrue(any(t.amount == 1850 for t in r.transactions))

    def test_revolut_fee_status_and_balance(self):
        r = self.read("revolut.csv")
        self.assertEqual(r.profile, "revolut")
        self.assertEqual(r.skipped, {"status reverted": 1, "status pending": 1})
        fees = [t for t in r.transactions if t.fee]
        self.assertEqual([t.amount for t in fees], [-0.35])
        self.assertTrue(all(t.internal for t in r.transactions if t.kind == "TOPUP"))
        self.assertTrue(r.balance_check["ok"])

    def test_n26_both_formats(self):
        new, old = self.read("n26.csv"), self.read("n26-legacy.csv")
        self.assertEqual((new.profile, old.profile), ("n26", "n26-legacy"))
        self.assertEqual(sum(t.amount for t in new.transactions), round(-42.10 - 19.90 + 1850 - 9.99, 2))
        self.assertIn("Stipendio marzo", old.transactions[1].description)

    def test_banco_bpm(self):
        r = self.read("banco-bpm.xlsx")
        self.assertEqual(r.profile, "banco-bpm")
        self.assertEqual([t.amount for t in r.transactions], [-1234.5, -23.4, 2100.0])

    def test_paypal(self):
        r = self.read("paypal.csv")
        self.assertEqual(r.profile, "paypal")
        self.assertEqual(sum(1 for t in r.transactions if t.internal), 2)
        self.assertEqual(r.transactions[0].date, D(2026, 9, 5))

    def test_generic_italian_csv(self):
        r = self.read("generic-it.csv")
        self.assertEqual(r.profile, "generic")
        self.assertFalse(r.verified)
        self.assertEqual(len(r.transactions), 40)
        self.assertTrue(r.balance_check["ok"])
        self.assertEqual(r.transactions[0].amount, -650.0)

    def test_old_xls_is_refused_clearly(self):
        with tempfile.NamedTemporaryFile(suffix=".xls") as f:
            f.write(b"\xd0\xcf\x11\xe0" + b"\x00" * 600)
            f.flush()
            with self.assertRaises(readers.ReadError):
                readers.read_file(f.name)


class Categories(unittest.TestCase):
    def cat(self, desc, amount=-10.0, overrides=None):
        tx = readers.Transaction(D(2026, 1, 1), amount, desc, "x", "generic")
        return analyze.Categoriser(overrides).categorise(tx)[0]

    def test_keywords(self):
        self.assertEqual(self.cat("PAGAMENTO POS ESSELUNGA MILANO"), "groceries")
        self.assertEqual(self.cat("ADDEBITO SDD NETFLIX INTERNATIONAL"), "digital_subscriptions")
        self.assertEqual(self.cat("PAGAMENTO POS STUDIO DENTISTICO DOTT. BIANCHI"), "health")
        self.assertEqual(self.cat("PAGAMENTO POS CLINICA VETERINARIA AMICI"), "pets_vet")
        self.assertEqual(self.cat("PAGAMENTO CARTA ATM MILANO ABBONAMENTO"), "transport")
        self.assertEqual(self.cat("PRELIEVO BANCOMAT ATM 1234"), "cash")
        self.assertEqual(self.cat("IMPOSTA DI BOLLO SU C/C"), "bank_fees")
        self.assertEqual(self.cat("BOLLO AUTO ACI"), "taxes")
        self.assertEqual(self.cat("BONIFICO EMOLUMENTI ACME", 1850), "income")
        self.assertEqual(self.cat("RIMBORSO AMAZON", 20), "shopping")
        self.assertEqual(self.cat("PAGAMENTO POS THE SPACE CINEMA"), "leisure")
        self.assertEqual(self.cat("ACME SRL FATTURA 123"), "uncategorized")
        self.assertEqual(self.cat("BONIFICO DA MARIO", 50), "other_income")

    def test_overrides(self):
        o = {"merchants": {"ACME FATTURA": "housing"}, "contains": [{"text": "mensa", "category": "restaurants"}],
             "internal": ["CONTO DEPOSITO"]}
        self.assertEqual(self.cat("ACME SRL FATTURA 123", overrides=o), "housing")
        self.assertEqual(self.cat("PAGAMENTO MENSA AZIENDALE", overrides=o), "restaurants")
        self.assertEqual(self.cat("BONIFICO CONTO DEPOSITO", overrides=o), "transfers")

    def test_merchant_key_strips_noise(self):
        self.assertEqual(analyze.merchant_key("PAGAMENTO POS ESSELUNGA MILANO 12/10/2026 ORE 18.32 CARTA N. 1234"),
                         "ESSELUNGA MILANO")

    def test_masking(self):
        text = analyze.mask("BONIFICO IT60X0542811101000000123456 CF RSSMRA80A01H501U CARTA 4111 1111 1111 1111")
        for secret in ("IT60X0542811101000000123456", "RSSMRA80A01H501U", "4111 1111 1111 1111"):
            self.assertNotIn(secret, text)


class Analysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out, cls.html = run(FIX / "fineco.xlsx", FIX / "revolut.csv")
        cls.rec = {r["merchant"]: r for r in cls.out["recurring"]}

    def test_totals_and_transfers(self):
        self.assertEqual(self.out["processing"]["internal_matched"], 2)
        self.assertEqual(self.out["summary"]["totals"]["income"], 11100.0)
        self.assertGreaterEqual(self.out["coverage"]["share"], 0.95)

    def test_subscriptions(self):
        netflix = next(v for k, v in self.rec.items() if k.startswith("NETFLIX"))
        self.assertEqual(netflix["period"], "mensile")
        self.assertEqual(netflix["price_change"]["pct"], 10.7)
        self.assertEqual(netflix["yearly_cost"], round(15.49 * 12, 2))
        audible = next(v for k, v in self.rec.items() if k.startswith("AUDIBLE"))
        self.assertTrue(audible["trial_converted"])
        self.assertIsNone(audible["price_change"])
        self.assertFalse(any(k.startswith("GLOVO") for k in self.rec))      # irregular amounts
        enel = next(v for k, v in self.rec.items() if k.startswith("ENEL"))
        self.assertEqual(enel["period"], "bimestrale")

    def test_bank_costs(self):
        types = {i["type"]: i["total"] for i in self.out["bank_costs"]["items"]}
        self.assertEqual(types["bollo"], 17.10)
        self.assertEqual(types["plan"], round(3.95 * 6, 2))

    def test_anomalies(self):
        kinds = {a["type"] for a in self.out["anomalies"]}
        self.assertTrue({"duplicate", "unusual", "large_new"} <= kinds)

    def test_deductions_without_and_with_children(self):
        types = {d["type"] for d in self.out["deductions"]}
        self.assertEqual(types, {"health", "vet", "public_transport"})
        out, _ = run(FIX / "fineco.xlsx", extra=["--children"])
        self.assertIn("sport", {d["type"] for d in out["deductions"]})

    def test_report_is_offline_and_private(self):
        self.assertIn("Content-Security-Policy", self.html)
        self.assertNotIn("http://", self.html.split("<script id=\"data\"")[0].replace("http://www.w3.org", ""))
        self.assertNotRegex(self.html, r"<(script|link)[^>]+src=")
        self.assertIn('"language":"it"', self.html)

    def test_overlapping_exports_are_deduplicated(self):
        out, _ = run(FIX / "fineco.xlsx", FIX / "fineco.xlsx")
        self.assertGreater(out["processing"]["duplicates_dropped"], 100)
        self.assertEqual(out["summary"]["totals"]["income"], 11100.0)

    def test_paypal_funding_not_double_counted(self):
        bank = FIX / "_bank_paypal.csv"
        bank.write_text("Data contabile;Descrizione;Importo\n05/09/2026;PAGAMENTO PAYPAL *ZALANDO;-59,90\n"
                        "06/09/2026;PAGAMENTO POS CONAD;-20,00\n", encoding="utf-8")
        try:
            out, _ = run(bank, FIX / "paypal.csv")
        finally:
            bank.unlink()
        self.assertEqual(out["processing"]["paypal_funding"], 1)
        self.assertEqual(out["summary"]["totals"]["expenses"], round(20 + 59.90 + 18.00, 2))

    def test_english(self):
        out, html = run(FIX / "n26.csv", extra=["--lang", "en"])
        self.assertIn('"language":"en"', html)
        self.assertEqual(out["summary"]["totals"]["income"], 1850.0)


if __name__ == "__main__":
    unittest.main()
