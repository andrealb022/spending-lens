# Changelog

## Unreleased
- Listed on Agensi: README install option and a flat zip in `dist/agensi/` from `scripts/package.sh`.
- SKILL.md states the Python 3.11+ requirement in `compatibility`.

## 1.0.0 — 2026-12-01
- First release: CSV/XLSX readers (standard library only), verified profiles
  for Fineco, Revolut, N26 (current and older), Banco BPM YouWeb and PayPal,
  generic detector for other banks, balance check.
- Categories with an Italian merchant dictionary and agent-written overrides.
- Recurring payments (price increases, trials turned paid), bank costs,
  anomalies, possible 730 deductions.
- Offline HTML report (light/dark, mobile), synthetic fixtures and tests.
