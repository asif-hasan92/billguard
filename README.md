# BillGuard Pro

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25822123.svg)](https://doi.org/10.5281/zenodo.25822123)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Free, open-source billing integrity screening for home care agencies and Medicaid managed care plans.**

BillGuard Pro cross-checks visit records you already have (clock-in and clock-out times, billed hours, authorizations) to find billing problems **before claims are paid or audited**, and explains every flag in plain language.

### [Try it in your browser](https://asif-hasan92.github.io/billguard/)
No install and no upload. Your file is processed inside your own browser and never leaves your computer. The first load takes about 30 seconds.

> **Flags are leads for human review, not proof of fraud.** All sample data here is synthetic, so the demo numbers are not real-world accuracy.

## What it checks
- Billed hours above clocked hours
- Billed hours above authorization
- Overlapping or duplicate visits
- Impossible travel between visits
- Excessive daily hours
- Heavy manual time entry
- Identical clock times and GPS mismatches
- Statistical outliers (unsupervised Isolation Forest, no labeled fraud data needed)

## What you get
- Every visit ranked by risk score (0 to 100) with a High, Medium or Low review priority
- Estimated dollars at risk
- A plain-language reason and a suggested first step for each flag
- A shareable HTML report with charts, plus a CSV of all flags

## How to use it
1. **Using HHAeXchange?** Export your visits and upload the file as it is. BillGuard recognizes HHAeXchange headers (Visit Start Time, Visit End Time, EVV Start Time, Billed Hours, Caregiver Code, Patient ID and more) and works out EVV, IVR or manual entry from the EVV columns.
2. **Other system?** Download a template from the [web app](https://asif-hasan92.github.io/billguard/) (also in `data/`) and paste your data in.
3. Use your own pseudonymous codes, never names or Medicaid IDs. Choose **Upload my CSV**, check the column matching, review the ranked flags and charts, and download the report.

### Input columns
Required: `visit_id, caregiver_id, patient_id, clock_in, clock_out, billed_hours`

Optional (a check is skipped when its column is missing): `authorized_hours`, `hourly_rate` (or enter a typical rate on screen), `clock_method` (EVV/IVR/MANUAL), `gps_match` (Y/N)

HHAeXchange column names follow its published export and import layouts. Any column that is not matched automatically can be chosen on screen. See `docs/USER_GUIDE.md` for the full field guide. `data/hhaexchange_style_sample.csv` is a synthetic example.

## Run it on your own computer
```bash
pip install -r requirements.txt
streamlit run app.py                     # same app as the web version
python run.py --demo                     # fake data, writes results/report.html
python run.py --input my_visits.csv      # your data, stays on your computer
```
See `docs/sample_results/` for an example report.

## Test
```bash
PYTHONPATH=src pytest -q
```
The test plants known patterns in synthetic data and checks they are caught. That checks the code works as designed. It is not a claim about accuracy on real claims.

## Documentation
- `docs/USER_GUIDE.md` for agencies and plans
- `docs/BUILD_GUIDE.md` for developers (architecture, rules, how to extend)

## Cite
See `CITATION.cff`, or cite the archive: https://doi.org/10.5281/zenodo.25822123
