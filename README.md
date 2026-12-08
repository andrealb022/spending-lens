<h1 align="center">Spending Lens</h1>

<p align="center">
  An agent skill that turns the movements you export from your bank into an <b>offline report</b>:
  where your money goes, every subscription, what your bank costs you, what looks wrong.
  <br>
  Built for Italian banks and apps, works with any CSV or Excel export.
</p>

<p align="center">
  <a href="#english">English</a> · <a href="#italiano">Italiano</a>
</p>

<p align="center">
  <a href="https://github.com/andrealb022/spending-lens/actions/workflows/ci.yml"><img src="https://github.com/andrealb022/spending-lens/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/network-none-brightgreen" alt="No network">
</p>

<p align="center">
  Part of <a href="https://github.com/andrealb022/skills"><b>andrealb022/skills</b></a>, a catalog of agent skills for everyday work and life.
</p>

<p align="center">
  <img src="docs/screenshot.png" width="760" alt="Spending Lens report: monthly spending and income, categories, recurring payments">
</p>

---

## English

### What it does

Give the agent one or more exports (CSV or Excel) from your bank, Revolut,
N26 or PayPal. You get back one HTML file that opens in any browser:

| Section | What you see |
|---|---|
| **Overview** | Spent, income, net, average month, spending by month and by category |
| **Recurring payments** | Every subscription and bill with frequency, yearly cost and next charge. Flags **price increases** and **free trials that turned paid** |
| **What your bank costs you** | Account fees, commissions, stamp duty, interest, with a yearly estimate |
| **Worth a look** | Possible double charges, unusual amounts, large payments to new merchants, foreign-currency payments |
| **Possible 730 deductions** 🇮🇹 | Medical, vet, education, nursery, public transport passes, children's sport, grouped by tax year, as candidates to check |
| **Transactions** | Search and filter by category and month |

Try it: open [examples/report.example.html](examples/report.example.html)
(download it and open it locally), built from synthetic data in
[examples/](examples).

### What makes it different

- **Your data never leaves your computer.** Standard-library Python, no
  network. The report is one file with no external resources, and its
  Content-Security-Policy forbids any connection. IBANs, card numbers and tax
  codes are masked.
- **Italian banks first.** Excel and CSV quirks (decimal comma, preamble
  rows, money in and money out in separate columns, pending rows), a
  dictionary of Italian merchants, Italian bank costs (*imposta di bollo*,
  *canone*) and the 730 return.
- **It checks itself.** When the export has a running balance, every
  amount is checked against it. Overlapping exports are de-duplicated, and
  transfers between your own accounts are not counted as spending.
- **The agent does the last mile.** What the dictionary can't place, the
  agent categorises once and saves in an overrides file reused next time.

### Supported exports

| Bank / app | Format | Status |
|---|---|---|
| Fineco | Excel (Conto → Movimenti → Esporta) | ✅ verified profile |
| Revolut | CSV statement | ✅ verified profile |
| N26 | CSV (current and older format) | ✅ verified profile |
| Banco BPM | YouWeb Excel ("Saldo e movimenti") | ✅ verified profile |
| PayPal | Activity CSV, English headers | ✅ verified profile |
| Intesa Sanpaolo, UniCredit, BPER, BancoPosta, ING, Hype, BBVA, others | CSV / Excel | ⚙️ generic detector: should work, not verified |

"Verified" means the column layout was checked against a real export
documented in a public source, listed in
[`data/profiles.toml`](skills/spending-lens/data/profiles.toml). PDF
statements and old binary `.xls` files are not read: export CSV or Excel
instead (the agent can convert `.xls` when LibreOffice is available).

Your bank isn't verified? [Add a profile](skills/spending-lens/references/adding-a-bank.md)
with a synthetic test file. Please never share a real export.

### Installation

<details open>
<summary><b>Claude Code: plugin (recommended)</b></summary>

```text
/plugin marketplace add andrealb022/skills
/plugin install spending-lens@andrealb022-skills
```

The first command adds the [whole catalog](https://github.com/andrealb022/skills),
so you can install the other skills from it later.
</details>

<details>
<summary><b>Claude Code: manual copy</b></summary>

```bash
git clone https://github.com/andrealb022/spending-lens.git
mkdir -p ~/.claude/skills
cp -r spending-lens/skills/spending-lens ~/.claude/skills/
```
</details>

<details>
<summary><b>claude.ai and Claude Desktop</b></summary>

1. Download `spending-lens.zip` from the [latest release](https://github.com/andrealb022/spending-lens/releases/latest).
2. Make sure **Code execution and file creation** is enabled in *Settings → Capabilities*.
3. Go to *Customize → Skills*, click **+**, then **Create skill → Upload a skill**, and choose the zip.
4. Toggle the skill on.
</details>

<details>
<summary><b>Cursor, Codex, Gemini CLI, Copilot and other agents</b></summary>

```bash
npx skills add andrealb022/spending-lens        # current project
npx skills add andrealb022/spending-lens -g     # all projects
```

The agent needs to be able to run Python 3.11+.
</details>

<details>
<summary><b>Agensi: one-click install</b></summary>

Spending Lens is also on [Agensi](https://agensi.io), the skill marketplace for
Claude Code, Codex, Cursor and other agents. Install it from there and new
versions reach your agent automatically.
</details>

### Usage

Export the movements from your bank's website or app (3 to 12 months works
best), then ask, for example:

- *"Here's my Fineco export and my Revolut CSV: where does my money go?"*
- *"Which subscriptions am I paying for, and did any of them get more expensive?"*
- *"How much does my bank cost me in a year?"*

You can also run the engine yourself:

```bash
python3 skills/spending-lens/scripts/lens.py export.xlsx revolut.csv --out report.html --lang en
```

> Spending Lens is an analysis tool, not financial or tax advice. Deductions
> are candidates: check them against your receipts and the official rules.

### Repository layout

```text
skills/spending-lens/
├── SKILL.md              instructions for the agent
├── scripts/              lens.py (CLI), readers.py, analyze.py, report.py
├── data/                 profiles.toml, merchants.toml, deductions.toml
├── references/           overrides format, how to add a bank
└── evals/                test cases for the agent (not in the zip)
tests/                    unit tests and a synthetic-data generator
examples/                 synthetic exports and the report they produce
```

### Development

```bash
python3 tests/make_fixtures.py               # regenerate synthetic exports
python3 -m unittest discover -s tests        # unit tests
python3 scripts/validate.py                  # validate the skill
./scripts/package.sh                         # build dist/spending-lens.zip
cd skills/spending-lens && claude plugin eval .   # agent test cases (Claude Code)
```

Contributions are welcome, especially verified profiles and merchant
keywords. Use synthetic data only.

### License

[MIT](LICENSE) © andrealb022

---

## Italiano

### Cosa fa

Dai all'agente uno o più export dei movimenti (CSV o Excel) della tua banca,
di Revolut, N26 o PayPal. Ricevi un file HTML che si apre in qualsiasi browser:

| Sezione | Cosa vedi |
|---|---|
| **Panoramica** | Spese, entrate, saldo, mese medio, spese per mese e per categoria |
| **Pagamenti ricorrenti** | Abbonamenti e bollette con frequenza, costo annuo e prossimo addebito. Segnala **aumenti di prezzo** e **prove gratuite diventate a pagamento** |
| **Quanto ti costa la banca** | Canoni, commissioni, imposta di bollo, interessi, con la stima annua |
| **Da controllare** | Possibili addebiti doppi, importi insoliti, spese grandi verso esercenti nuovi, pagamenti in valuta estera |
| **Possibili detrazioni 730** | Spese sanitarie, veterinarie, istruzione, asilo nido, abbonamenti ai mezzi, sport dei figli, per anno fiscale, come candidati da verificare |
| **Movimenti** | Ricerca e filtri per categoria e mese |

Provalo: apri [examples/report.example.html](examples/report.example.html)
(scaricalo e aprilo in locale), creato con dati inventati in
[examples/](examples).

### Cosa la rende diversa

- **I tuoi dati non escono dal computer.** Python standard, niente rete. Il
  report è un unico file senza risorse esterne e la sua
  Content-Security-Policy vieta qualsiasi connessione. IBAN, numeri di carta e
  codici fiscali vengono mascherati.
- **Prima le banche italiane.** Le stranezze degli export (virgola decimale,
  righe di intestazione, entrate e uscite in colonne separate, movimenti non
  contabilizzati), un dizionario di esercenti italiani, i costi bancari
  italiani (imposta di bollo, canone) e il 730.
- **Si controlla da sola.** Se l'export ha il saldo progressivo, ogni
  importo viene verificato. Gli export sovrapposti non creano doppioni e i
  giroconti tra i tuoi conti non contano come spese.
- **L'ultimo miglio lo fa l'agente.** Quello che il dizionario non riconosce,
  l'agente lo classifica una volta e lo salva in un file riusato la volta
  dopo.

### Export supportati

| Banca / app | Formato | Stato |
|---|---|---|
| Fineco | Excel (Conto → Movimenti → Esporta) | ✅ profilo verificato |
| Revolut | Estratto CSV | ✅ profilo verificato |
| N26 | CSV (formato attuale e precedente) | ✅ profilo verificato |
| Banco BPM | Excel YouWeb ("Saldo e movimenti") | ✅ profilo verificato |
| PayPal | CSV attività, intestazioni in inglese | ✅ profilo verificato |
| Intesa Sanpaolo, UniCredit, BPER, BancoPosta, ING, Hype, BBVA, altre | CSV / Excel | ⚙️ riconoscimento automatico: dovrebbe funzionare, non verificato |

"Verificato" significa che la struttura delle colonne è stata controllata su
un export reale documentato in una fonte pubblica, indicata in
[`data/profiles.toml`](skills/spending-lens/data/profiles.toml). Gli
estratti conto PDF e i vecchi `.xls` binari non vengono letti: esporta in CSV
o Excel (se c'è LibreOffice, l'agente converte i `.xls`).

La tua banca non è verificata? [Aggiungi un profilo](skills/spending-lens/references/adding-a-bank.md)
con un file di test inventato. Non condividere mai un export reale.

### Installazione

<details open>
<summary><b>Claude Code: plugin (consigliato)</b></summary>

```text
/plugin marketplace add andrealb022/skills
/plugin install spending-lens@andrealb022-skills
```

Il primo comando aggiunge l'[intero catalogo](https://github.com/andrealb022/skills),
così in seguito puoi installare da lì anche le altre skill.
</details>

<details>
<summary><b>Claude Code: copia manuale</b></summary>

```bash
git clone https://github.com/andrealb022/spending-lens.git
mkdir -p ~/.claude/skills
cp -r spending-lens/skills/spending-lens ~/.claude/skills/
```
</details>

<details>
<summary><b>claude.ai e Claude Desktop</b></summary>

1. Scarica `spending-lens.zip` dall'[ultima release](https://github.com/andrealb022/spending-lens/releases/latest).
2. Controlla che **Esecuzione di codice e creazione di file** sia attiva in *Impostazioni → Funzionalità*.
3. Vai in *Personalizza → Skill*, clicca **+**, poi **Crea skill → Carica una skill** e scegli lo zip.
4. Attiva la skill.
</details>

<details>
<summary><b>Cursor, Codex, Gemini CLI, Copilot e altri agenti</b></summary>

```bash
npx skills add andrealb022/spending-lens        # progetto corrente
npx skills add andrealb022/spending-lens -g     # tutti i progetti
```

L'agente deve poter eseguire Python 3.11 o successivo.
</details>

<details>
<summary><b>Agensi: installazione in un clic</b></summary>

Spending Lens è anche su [Agensi](https://agensi.io), il marketplace di skill per
Claude Code, Codex, Cursor e altri agenti. Installala da lì e le nuove
versioni arrivano all'agente in automatico.
</details>

### Come si usa

Esporta i movimenti dal sito o dall'app della banca (da 3 a 12 mesi è
l'ideale) e chiedi, per esempio:

- *"Ecco l'export di Fineco e il CSV di Revolut: dove vanno i miei soldi?"*
- *"Quali abbonamenti sto pagando? Qualcuno è aumentato?"*
- *"Quanto mi costa la banca in un anno?"*

Puoi anche lanciare il motore da solo:

```bash
python3 skills/spending-lens/scripts/lens.py export.xlsx revolut.csv --out report.html
```

> Spending Lens è uno strumento di analisi, non una consulenza finanziaria o
> fiscale. Le detrazioni sono candidati: verificale con scontrini, fatture e
> regole ufficiali.

### Sviluppo

```bash
python3 tests/make_fixtures.py               # rigenera gli export di prova
python3 -m unittest discover -s tests        # test unitari
python3 scripts/validate.py                  # valida la skill
./scripts/package.sh                         # crea dist/spending-lens.zip
cd skills/spending-lens && claude plugin eval .   # casi di test per l'agente (Claude Code)
```

I contributi sono benvenuti, soprattutto profili verificati e parole chiave
per gli esercenti. Usa solo dati inventati.

### Licenza

[MIT](LICENSE) © andrealb022
