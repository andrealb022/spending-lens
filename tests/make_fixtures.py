"""Generate synthetic exports (fake data) in every supported layout.

Run from the repository root: python3 tests/make_fixtures.py
Writes tests/fixtures/* and examples/*. All names and amounts are invented.
"""
import csv
import datetime as dt
import random
from pathlib import Path

from xlsx_writer import write_xlsx

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
EX = ROOT / "examples"
D = dt.date


def it_amount(x: float) -> str:
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main_account(start=D(2026, 6, 1), months=6, seed=7):
    """A realistic half-year on a main current account: (date, amount, description)."""
    rnd = random.Random(seed)
    tx = []
    for m in range(months):
        y, mo = divmod(start.month - 1 + m, 12)
        base = D(start.year + y, mo + 1, 1)
        day = lambda d: base.replace(day=d)  # noqa: E731
        tx += [
            (day(1), -650.00, "BONIFICO A FAVORE DI ROSSI IMMOBILIARE SRL AFFITTO"),
            (day(27), 1850.00, "BONIFICO A VOSTRO FAVORE EMOLUMENTI ACME SPA"),
            (day(15), -(13.99 if m < 3 else 15.49), "ADDEBITO SDD NETFLIX INTERNATIONAL B.V."),
            (day(3), -10.99, "PAGAMENTO CARTA SPOTIFY P1234567 STOCKHOLM"),
            (day(20), -2.99, "PAGAMENTO CARTA APPLE.COM/BILL ICLOUD"),
            (day(5), -39.90, "ADDEBITO SDD PALESTRA FITLIFE SSD"),
            (day(12), -29.90, "ADDEBITO SDD TIM SPA FATTURA"),
            (day(28), -3.95, "CANONE MENSILE CONTO"),
            (day(8), -39.00, "PAGAMENTO CARTA ATM MILANO ABBONAMENTO MENSILE"),
        ]
        if m % 2 == 0:
            tx.append((day(18), -round(rnd.uniform(70, 110), 2), "ADDEBITO SDD ENEL ENERGIA BOLLETTA"))
        if m % 3 == 2:
            tx.append((day(30) if mo + 1 != 2 else day(28), -8.55, "IMPOSTA DI BOLLO SU C/C"))
        for w in range(4):
            shop = rnd.choice(["ESSELUNGA MILANO", "CONAD CITY", "LIDL ITALIA", "ESSELUNGA MILANO"])
            tx.append((day(2 + w * 7), -round(rnd.uniform(28, 85), 2), f"PAGAMENTO POS {shop}"))
        for _ in range(rnd.randint(2, 4)):
            tx.append((day(rnd.randint(1, 27)), -round(rnd.uniform(9, 48), 2),
                       f"PAGAMENTO POS {rnd.choice(['TRATTORIA DA MARIO', 'BAR CENTRALE', 'PIZZERIA NAPOLI', 'SUSHI KO'])}"))
        tx.append((day(rnd.randint(1, 27)), -round(rnd.uniform(15, 32), 2), "PAGAMENTO CARTA GLOVO*ORDER"))
        tx.append((day(rnd.randint(1, 27)), -round(rnd.uniform(18, 45), 2), "PAGAMENTO CARTA TRENITALIA WEB"))
        tx.append((day(rnd.randint(1, 27)), -50.00, "PRELIEVO BANCOMAT ATM 1234"))
    tx += [
        (D(2026, 7, 9), -18.50, "PAGAMENTO POS FARMACIA SAN MARCO"),
        (D(2026, 9, 14), -24.30, "PAGAMENTO POS FARMACIA SAN MARCO"),
        (D(2026, 10, 2), -120.00, "PAGAMENTO POS STUDIO DENTISTICO DOTT. BIANCHI"),
        (D(2026, 8, 21), -65.00, "PAGAMENTO POS CLINICA VETERINARIA AMICI"),
        (D(2026, 9, 3), -49.99, "PAGAMENTO CARTA AMAZON EU SARL"),
        (D(2026, 9, 3), -49.99, "PAGAMENTO CARTA AMAZON EU SARL"),
        (D(2026, 10, 22), -899.00, "PAGAMENTO POS MEDIAWORLD MILANO"),
        (D(2026, 11, 7), -268.40, "PAGAMENTO POS ESSELUNGA MILANO"),
        (D(2026, 7, 10), -1.00, "COMMISSIONE BONIFICO"),
        (D(2026, 8, 4), -0.99, "PAGAMENTO CARTA AUDIBLE ABBONAMENTO"),
        (D(2026, 9, 4), -9.99, "PAGAMENTO CARTA AUDIBLE ABBONAMENTO"),
        (D(2026, 10, 4), -9.99, "PAGAMENTO CARTA AUDIBLE ABBONAMENTO"),
        (D(2026, 11, 4), -9.99, "PAGAMENTO CARTA AUDIBLE ABBONAMENTO"),
        (D(2026, 7, 1), -200.00, "BONIFICO A FAVORE DI REVOLUT RICARICA"),
        (D(2026, 9, 1), -200.00, "BONIFICO A FAVORE DI REVOLUT RICARICA"),
        (D(2026, 8, 30), -36.00, "PAGAMENTO CARTA ASD TENNIS CLUB GIOVANI"),
    ]
    return sorted(tx)


def write_fineco(path, tx):
    rows = [["Conto Corrente n. 0000000 - Intestazione Conto: MARIO ROSSI"], ["Risultato ricerca movimenti"], [],
            ["Data_Operazione", "Data_Valuta", "Entrate", "Uscite", "Descrizione", "Descrizione_Completa", "Stato"]]
    for d, a, desc in reversed(tx):
        short = desc.split(" ")[0] + " " + desc.split(" ")[1] if " " in desc else desc
        rows.append([d, d, a if a > 0 else None, a if a < 0 else None, short.title(), desc, "Contabilizzato"])
    rows.insert(4, ["-", D(2026, 11, 30), None, -12.40, "Pagamento Visa", "PAGAMENTO CARTA BAR CENTRALE", "Autorizzato"])
    write_xlsx(path, rows, "Movimenti")


def write_revolut(path):
    rows = [["Type", "Product", "Started Date", "Completed Date", "Description", "Amount", "Fee", "Currency", "State", "Balance"]]
    bal = 0.0
    events = [
        ("TOPUP", D(2026, 7, 1), "Top-up by *1234", 200.00, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 7, 14), "Ryanair", -84.30, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 7, 20), "Booking.com", -112.00, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 8, 2), "Uber", -18.40, 0.35, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 8, 5), "Steam", -19.99, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 8, 9), "Bar Centrale", -6.50, 0, "EUR", "REVERTED"),
        ("TOPUP", D(2026, 9, 1), "Top-up by *1234", 200.00, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 9, 6), "Deliveroo", -27.80, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 10, 11), "Airbnb", -146.00, 0, "EUR", "COMPLETED"),
        ("CARD_PAYMENT", D(2026, 11, 2), "Spotify", -10.99, 0, "EUR", "PENDING"),
    ]
    for kind, d, desc, amt, fee, cur, state in events:
        if state == "COMPLETED":
            bal += amt - fee
        rows.append([kind, "Current", f"{d} 10:12:00", f"{d} 10:12:05" if state == "COMPLETED" else "",
                     desc, f"{amt:.2f}", f"{fee:.2f}", cur, state, f"{bal:.2f}" if state == "COMPLETED" else ""])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)


def write_n26(path, legacy=False):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if legacy:
            w.writerow(["Date", "Payee", "Account number", "Transaction type", "Payment reference",
                        "Amount (EUR)", "Amount (Foreign Currency)", "Type Foreign Currency", "Exchange Rate"])
            w.writerow(["2026-03-02", "Esselunga", "", "MasterCard Payment", "", "-54.20", "", "", ""])
            w.writerow(["2026-03-05", "ACME SPA", "IT00X0000000000000000000000", "Income", "Stipendio marzo", "1800.00", "", "", ""])
            w.writerow(["2026-03-09", "Netflix", "", "MasterCard Payment", "", "-13.99", "", "", ""])
        else:
            w.writerow(["Booking Date", "Value Date", "Partner Name", "Partner Iban", "Type", "Payment Reference",
                        "Account Name", "Amount (EUR)", "Original Amount", "Original Currency", "Exchange Rate"])
            w.writerow(["2026-10-02", "2026-10-02", "Conad", "", "Presentment", "", "Main Account", "-42.10", "", "", ""])
            w.writerow(["2026-10-03", "2026-10-03", "Amazon", "", "Presentment", "", "Main Account", "-19.90", "", "", ""])
            w.writerow(["2026-10-27", "2026-10-27", "ACME SPA", "IT00X0000000000000000000000", "Credit Transfer",
                        "Stipendio ottobre", "Main Account", "1850.00", "", "", ""])
            w.writerow(["2026-10-28", "2026-10-28", "Apple", "", "Presentment", "", "Main Account", "-9.99", "-11.50", "USD", "0.87"])


def write_banco_bpm(path):
    rows = [["Data Contabile", "Data Valuta", "Importo", "Divisa", "Causale / Descrizione", "Stato", "Canale"],
            ["14/11/2026", "14/11/2026", "-1.234,50", "EUR", "BONIFICO A FAVORE DI MOBILI SRL", "Contabilizzato", "Internet"],
            ["12/11/2026", "12/11/2026", "-23,40", "EUR", "PAGAMENTO POS CONAD SUPERSTORE", "Contabilizzato", "POS"],
            ["10/11/2026", "10/11/2026", "2.100,00", "EUR", "BONIFICO A VOSTRO FAVORE STIPENDIO", "Contabilizzato", ""],
            ["15/11/2026", "15/11/2026", "-8,00", "EUR", "PAGAMENTO POS BAR SPORT", "Non contabilizzato", "POS"]]
    write_xlsx(path, rows, "movimentiConto")


def write_paypal(path):
    head = ["Date", "Time", "TimeZone", "Name", "Type", "Status", "Currency", "Gross", "Fee", "Net",
            "From Email Address", "To Email Address", "Transaction ID", "Balance"]
    rows = [
        ["05/09/2026", "10:01:02", "CEST", "Zalando SE", "Express Checkout Payment", "Completed", "EUR", "-59.90", "0.00", "-59.90", "", "", "1A", "0.00"],
        ["05/09/2026", "10:01:02", "CEST", "", "General Card Deposit", "Completed", "EUR", "59.90", "0.00", "59.90", "", "", "1B", "59.90"],
        ["21/09/2026", "18:30:00", "CEST", "Vinted", "Express Checkout Payment", "Completed", "EUR", "-18.00", "0.00", "-18.00", "", "", "2A", "0.00"],
        ["21/09/2026", "18:30:00", "CEST", "", "Bank Deposit to PP Account", "Completed", "EUR", "18.00", "0.00", "18.00", "", "", "2B", "18.00"],
        ["25/09/2026", "09:00:00", "CEST", "Mario Bianchi", "Mobile Payment", "Pending", "EUR", "-10.00", "0.00", "-10.00", "", "", "3A", "0.00"],
    ]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)


def write_generic_it(path, tx):
    """Italian CSV the generic detector must handle: preamble, ';', Dare/Avere-style columns, saldo."""
    bal = 2500.00
    lines = ["Lista movimenti;;;;;", "Conto: ****1234;;;;;", ";;;;;",
             "Data contabile;Data valuta;Descrizione operazioni;Addebiti (euro);Accrediti (euro);Saldo"]
    for d, a, desc in tx:
        bal += a
        lines.append(f"{d:%d/%m/%Y};{d:%d/%m/%Y};{desc};{it_amount(-a) if a < 0 else ''};"
                     f"{it_amount(a) if a > 0 else ''};{it_amount(bal)}")
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("cp1252"))


def main():
    FIX.mkdir(parents=True, exist_ok=True)
    EX.mkdir(exist_ok=True)
    tx = main_account()
    write_fineco(FIX / "fineco.xlsx", tx)
    write_revolut(FIX / "revolut.csv")
    write_n26(FIX / "n26.csv")
    write_n26(FIX / "n26-legacy.csv", legacy=True)
    write_banco_bpm(FIX / "banco-bpm.xlsx")
    write_paypal(FIX / "paypal.csv")
    write_generic_it(FIX / "generic-it.csv", tx[:40])
    write_fineco(EX / "example-fineco.xlsx", tx)
    write_revolut(EX / "example-revolut.csv")
    print("fixtures written")


if __name__ == "__main__":
    main()
