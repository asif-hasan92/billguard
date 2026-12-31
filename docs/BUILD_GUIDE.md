# BillGuard Pro Light: Architecture and Build Guide

## 1. Goal
A small, honest, verifiable open source tool that backs your papers with working code and gives media and letter writers something real to look at. Not a platform.

## 2. Architecture
```
CSV upload or synthetic sample
        |
 schema.py   validate columns, parse times, compute clocked hours, drop invalid rows
        |
 rules.py    9 explicit checks -> hits (visit, rule, weight, reason, dollars)
 anomaly.py  Isolation Forest -> anomaly score 0..1 per visit
        |
 pipeline.py combine: rule_risk = 1 - prod(1 - weight); risk = 100 * (1 - (1-rule_risk)(1-0.35*anomaly))
             dollars_at_risk = max per visit (no double counting)
             anomaly-only flags only if score >= 0.85, labeled "review manually"
        |
 app.py      Streamlit: metrics, ranked table, CSV download, chart by rule
```
Folders: `src/billguard/` (engine), `app.py` (UI), `tests/`, `data/` (sample), `docs/`.

## 3. Rules (tune thresholds in rules.py DEFAULTS)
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
| GPS_MISMATCH | agency marked clock in location as not matching |

## 4. Build steps
1. **Setup (30 min).** Create a GitHub repo (name it, replace `YOUR-USERNAME` in CITATION.cff and README). Copy this folder in. `pip install -r requirements.txt`.
2. **Run tests.** `PYTHONPATH=src pytest -q -s`. Then `streamlit run app.py` and try the sample data.
3. **Test on your own real pattern (1st Aide).** Export a small, de-identified extract with the columns above. Run it locally only. Ask your manager before using any company data, and do not commit real data to GitHub.
4. **Tune thresholds** with what you learn. Record each change and why in `docs/CHANGELOG.md`.
5. **Link papers to code.** For each paper add a short section in the README: paper title, DOI or link, and which module implements its idea. Do this only for papers that truly match.
6. **Deploy the demo (optional).** Streamlit Community Cloud, free, sample data only. Keep the privacy warning.
7. **Release v0.1.0** on GitHub, connect the repo to Zenodo, and put the DOI in CITATION.cff.
8. **Document.** Add a screenshot, a 2 minute demo video, and a short "how it works" page.

## 5. Evidence to keep (real numbers only)
GitHub stars, forks, clones and traffic (Insights tab), Zenodo downloads and views, demo traffic, and any real feedback emails. Save dated screenshots. Never buy stars or traffic.

## 6. Honest limits
- Test recall and false flag rate come from synthetic data that matches the rules by design. They show the code works, not how it performs on real claims.
- Real precision needs real reviewed flags. Add confirmed/false alarm feedback only when a real user exists.
- Impossible travel uses time gaps only, since no distance data is collected.
- Never present synthetic results as real results in any paper, letter or petition.

## 7. Later, only if real interest appears
Feedback buttons, anonymous usage counts, in browser (stlite) version, payroll cross check, OIG exclusion list check, per rule threshold sliders.
