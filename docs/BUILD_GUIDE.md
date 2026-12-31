# BillGuard Pro: Architecture and Developer Guide

## Goal
A small, transparent, verifiable open-source tool for billing integrity screening. Every flag comes from an explicit rule or a documented anomaly score, so a reviewer can see why it fired.

## Architecture
```
CSV upload or synthetic sample
        |
 ingest.py   match HHAeXchange and other headers to BillGuard columns, derive EVV/IVR/MANUAL from EVV columns
 schema.py   validate columns (6 required, 4 optional), parse times, compute clocked hours, drop invalid rows
        |
 rules.py    9 explicit checks -> hits (visit, rule, weight, reason, dollars)
 anomaly.py  Isolation Forest (pure NumPy, no scikit-learn) -> anomaly score 0..1 per visit
        |
 pipeline.py combine: rule_risk = 1 - prod(1 - weight); risk = 100 * (1 - (1-rule_risk)(1-0.35*anomaly))
             dollars_at_risk = max per visit (no double counting)
             anomaly-only flags only if score >= 0.85, labeled "review manually"
        |
 recommend.py priority (High >= 70, Medium >= 40) and a suggested first step per rule
 report.py    self-contained HTML report with charts
 app.py       Streamlit app (template download, field guide, upload, flags, charts, downloads)
 index.html   runs app.py fully in the browser (stlite, WebAssembly) on GitHub Pages
```
Folders: `src/billguard/` (engine), `app.py` (UI), `index.html` (browser loader), `tests/`, `data/` (sample and template), `docs/`.

## Rules (tune thresholds in rules.py DEFAULTS)
| Rule | Fires when |
|---|---|
| BILLED_OVER_CLOCKED | billed hours exceed clocked hours by more than 0.25h |
| BILLED_OVER_AUTHORIZED | billed exceeds authorized hours |
| OVERLAPPING_VISITS | same caregiver, overlapping times, different patients |
| IMPOSSIBLE_TRAVEL | starts under 5 minutes after leaving a different patient |
| EXCESSIVE_DAILY_HOURS | caregiver clocks over 16h in a day |
| HIGH_MANUAL_EDITS | caregiver has 5+ visits and over 40% manual entry |
| DUPLICATE_VISIT | same caregiver, patient and start time repeated |
| IDENTICAL_TIMES | 60%+ of 6+ visits share the same start and end time |
| GPS_MISMATCH | clock-in location marked as not matching |

## Develop
```bash
pip install -r requirements.txt
PYTHONPATH=src pytest -q          # tests
streamlit run app.py              # app
python run.py --demo              # command line, writes results/report.html
```
**Browser version:** `index.html` loads `app.py` and the files in `src/billguard/` with stlite. When you change a file, bump the `?v=` number on its URL in `index.html` so browsers fetch the new copy. Keep dependencies to pandas and numpy so the page loads fast.

## Adding a rule
1. Add a function and a weight in `rules.py` and register it in `run_rules`.
2. Add a suggested first step in `recommend.py` and a label in `report.py` (`RULE_LABEL`).
3. Add a planted pattern in `synth.py` and a test in `tests/`.

## Honest limits
- Test recall and false-flag rate come from synthetic data that matches the rules by design. They show the code works, not how it performs on real claims.
- Flags are leads for human review. The tool does not decide that anyone committed fraud.
- Never commit real patient or company data to this repository.
