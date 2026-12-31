# BillGuard (working name)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25822124.svg)](https://doi.org/10.5281/zenodo.25822124)

Open source screening for home care and Medicaid billing integrity. Give it visit and billing data, get a ranked list of records worth a human look, each with a plain English reason, a dollar estimate and a suggested next step.

**Flags are leads, not proof of fraud.** All sample data here is synthetic.

## Quick start
```bash
pip install -r requirements.txt
streamlit run app.py
```
Run it on your own computer for real data so nothing leaves your machine.

## Run without the web app
```bash
python run.py --demo                     # fake data, writes results/report.html
python run.py --input my_visits.csv      # your data, stays on your computer
```
See `docs/USER_GUIDE.md` and `docs/sample_results/` for an example report.

## Input (no PHI)
CSV with: `visit_id, caregiver_id, patient_id, clock_in, clock_out, clock_method (EVV/IVR/MANUAL), gps_match (Y/N), billed_hours, authorized_hours, hourly_rate`. Use your own pseudonymous IDs. See `data/sample_synthetic.csv`.

## What it checks
Billed over clocked, billed over authorized, overlapping visits, impossible travel, excessive daily hours, high manual entry rate, duplicate visits, identical time patterns, GPS mismatch, plus Isolation Forest anomaly scoring.

## Test
```bash
PYTHONPATH=src pytest -q
```
The test plants known patterns in synthetic data and checks they are caught. That checks the code works as designed. It is not a claim about accuracy on real claims.

## Cite
See `CITATION.cff`.
