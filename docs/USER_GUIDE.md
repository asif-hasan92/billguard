# BillGuard Pro User Guide (for agencies and plans)

BillGuard Pro is free, open-source billing integrity screening for home care agencies and Medicaid managed care plans. It finds billing problems before claims are paid or audited and explains each flag in plain language. **Flags are leads for human review, not proof of fraud.**

## Option A: use it in your browser (easiest)
Open https://asif-hasan92.github.io/billguard/ . Your file is processed inside your own browser and is not uploaded anywhere. The first load takes about 30 seconds.

**If you use HHAeXchange:** export your visits and upload the file as it is. BillGuard matches HHAeXchange headers automatically (Visit ID, Caregiver Code, Patient ID, Visit Start Time, Visit End Time, EVV Start Time, EVV End Time, Billed Hours, Authorized Hours, Bill Rate) and works out EVV, IVR or manual entry from the EVV columns: EVV when the EVV times match the visit times, IVR when only a clock-in phone number exists, otherwise manual. Column names follow HHAeXchange's published export layouts; reports in your account may label a column slightly differently, and you can pick any unmatched column on screen.

**If you use another system:** download a template, paste your data in, and delete the three example rows.

1. Choose **Upload my CSV**.
2. Check the column matching and fix anything that is wrong.
3. If your file has no billing rate, enter a typical hourly rate to estimate dollars at risk.
4. Review the ranked flags and charts, then download the report (HTML) and the flags (CSV).

## Field guide
Required columns are enough to run. Optional columns switch on extra checks; if one is missing, that check is skipped and the report says so.

| Column | Needed? | What it means | Format | Example |
|---|---|---|---|---|
| visit_id | Required | Unique ID of the visit or schedule | Text | V000123 |
| caregiver_id | Required | Your own code for the caregiver, not a name or SSN | Text | C017 |
| patient_id | Required | Your own code for the patient, not a name or Medicaid ID | Text | P0452 |
| clock_in | Required | Actual visit start | Date and time | 2026-01-05 09:00 |
| clock_out | Required | Actual visit end | Date and time | 2026-01-05 13:00 |
| billed_hours | Required | Hours on the claim or invoice | Number | 4.0 |
| authorized_hours | Optional | Hours authorized. Without it, the authorization check is skipped | Number | 5.0 |
| hourly_rate | Optional | Billing rate per hour. Without it, enter a typical rate to estimate dollars | Number | 19.00 |
| clock_method | Optional | EVV, IVR or MANUAL. Without it, the manual-entry check is skipped | Text | EVV |
| gps_match | Optional | Did the clock location match the patient address? Without it, the GPS check is skipped | Y or N | Y |

Leave out names, addresses, birth dates, Medicaid IDs and diagnoses. Rows with missing or invalid times or hours are skipped and counted on screen.

## Option B: run it on your own computer
1. Install Python 3.10 or newer from python.org.
2. Download this project (green **Code** button, then **Download ZIP**) and unzip it.
3. In a terminal in that folder run `pip install -r requirements.txt`.
4. Try fake data: `python run.py --demo`, then open `results/report.html`.
5. Your data: `python run.py --input my_visits.csv` (HHAeXchange and template headers are matched automatically; add `--map my_mapping.json` to override, see `data/mapping_example.json`; add `--rate 19` if your file has no rate column), or use the app with `streamlit run app.py`.

## How to read results
- **Priority High, Medium, Low** shows which flags to look at first (High is a score of 70 or more, Medium is 40 to 69).
- **Dollars at risk** is an estimate from hours and rates, counted once per visit. It is not a finding.
- Confirm every flag against source records before any action.

## Payers and MLTC plans
Use the same layout with one row per billed service. Treat `caregiver_id` as the rendering provider or agency code. A payer-specific view is planned.
