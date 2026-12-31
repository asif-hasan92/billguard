# BillGuard Pro User Guide (for agencies and plans)

BillGuard Pro is free, open-source billing integrity screening for home care agencies and Medicaid managed care plans. It finds billing problems before claims are paid or audited and explains each flag in plain language. **Flags are leads for human review, not proof of fraud.**

## Option A: use it in your browser (easiest)
Open https://asif-hasan92.github.io/billguard/ . Your file is processed inside your own browser and is not uploaded anywhere. The first load takes about 30 seconds.

1. Click **Download CSV template**.
2. Paste in your visit data, one row per visit, and delete the three example rows.
3. Choose **Upload my CSV**. If your headers differ, match them on screen.
4. Review the ranked flags and charts, then download the report (HTML) and the flags (CSV).

## Field guide
| Column | What it means | Format | Example |
|---|---|---|---|
| visit_id | Unique ID of the visit or claim line | Text | V000123 |
| caregiver_id | Your own code for the caregiver, not a name or SSN | Text | C017 |
| patient_id | Your own code for the patient, not a name or Medicaid ID | Text | P0452 |
| clock_in | Visit start from your EVV or IVR system | Date and time | 2026-01-05 09:00:00 |
| clock_out | Visit end from your EVV or IVR system | Date and time | 2026-01-05 13:00:00 |
| clock_method | How the visit was recorded | EVV, IVR or MANUAL | EVV |
| gps_match | Did the clock location match the patient address? | Y or N | Y |
| billed_hours | Hours on the claim or invoice | Number | 4.0 |
| authorized_hours | Hours authorized for that visit or day | Number | 5.0 |
| hourly_rate | Billing rate per hour in dollars | Number | 19.00 |

Leave out names, addresses, birth dates, Medicaid IDs and diagnoses. Rows with missing or invalid times or numbers are skipped and counted on screen.

## Option B: run it on your own computer
1. Install Python 3.10 or newer from python.org.
2. Download this project (green **Code** button, then **Download ZIP**) and unzip it.
3. In a terminal in that folder run `pip install -r requirements.txt`.
4. Try fake data: `python run.py --demo`, then open `results/report.html`.
5. Your data: `python run.py --input my_visits.csv` (add `--map my_mapping.json` if your headers differ; see `data/mapping_example.json`), or use the app with `streamlit run app.py`.

## How to read results
- **Priority High, Medium, Low** shows which flags to look at first (High is a score of 70 or more, Medium is 40 to 69).
- **Dollars at risk** is an estimate from hours and rates, counted once per visit. It is not a finding.
- Confirm every flag against source records before any action.

## Payers and MLTC plans
Use the same layout with one row per billed service. Treat `caregiver_id` as the rendering provider or agency code. A payer-specific view is planned.
