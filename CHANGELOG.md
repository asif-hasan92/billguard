# Changelog

## 0.2.0 (2026-12-31)
- **Runs in the browser.** Live app at https://asif-hasan92.github.io/billguard/ . Files are processed inside the visitor's browser and never uploaded.
- **HHAeXchange support.** Upload a HHAeXchange export as it is. Headers are matched automatically, and EVV, IVR or manual entry is worked out from the EVV columns. A column-matching panel lets you correct anything.
- **Fewer required columns.** Six are required (visit ID, caregiver, patient, start, end, billed hours). Authorized hours, billing rate, clock method and GPS match are optional. A check is skipped when its column is missing, and the app and report say so.
- **Templates and field guide** in the app: a HHAeXchange-style template and a plain template.
- **New report.** KPI cards, key findings, priority donut, risk distribution, issues per rule, top caregiver codes, flagged visits by day, and the top 25 visits to review. Self-contained, prints cleanly.
- **Faster load.** Isolation Forest rewritten in pure NumPy, so scikit-learn is no longer needed.
- Dollar estimates can use a typical hourly rate entered on screen (`--rate` on the command line).
- Tolerant Y/N parsing for GPS values (Y, N, TRUE, FALSE, 1, 0).
- Rewrote the README, user guide and developer guide.
- Synthetic validation is unchanged: 100% planted-pattern recall, about 77% precision and a 3.4% unplanted flag rate over 10 seeds. These come from synthetic data built to match the rules, not from real claims.

## 0.1.1 (2026-12-30)
- Renamed to BillGuard Pro, added Zenodo DOI and citation file.

## 0.1.0 (2026-12-30)
- First release: nine rules, anomaly scoring, Streamlit app, command line runner, synthetic data.
