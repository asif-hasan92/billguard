# BillGuard Pro User Guide (for agencies and plans)

BillGuard Pro runs **on your own computer**. Your data is not uploaded anywhere.

## 1. One time setup
1. Install Python 3.10 or newer from python.org.
2. Download this project (green **Code** button on GitHub, then **Download ZIP**) and unzip it.
3. Open a terminal in the folder and run: `pip install -r requirements.txt`

## 2. Try it with fake data
`python run.py --demo` then open `results/report.html` in your browser.

## 3. Use your own data
1. Export visits to a CSV. Replace names and IDs with codes. Leave out addresses, birth dates and Medicaid IDs.
2. If your column names differ, copy `data/mapping_example.json`, edit it to your headers, then run:
   `python run.py --input my_visits.csv --map my_mapping.json`
   Or use the app: `streamlit run app.py` and match columns on screen.
3. Open `results/report.html`. Each flag has a reason and a suggested next step. `flagged_records.csv` holds the full list.

## 4. How to read results
- **Priority High/Medium/Low** shows which flags to look at first.
- **Dollars at risk** is an estimate from hours and rates, not a finding.
- Flags are leads for human review. Confirm against source records before any action.

## 5. Payers and MLTC plans
Use the same file layout with one row per billed service. Treat `caregiver_id` as the rendering provider or agency code. A payer specific view is planned.
