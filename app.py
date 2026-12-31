import sys, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
import pandas as pd
import streamlit as st
from billguard import run_screening
from billguard.synth import generate
from billguard.schema import REQUIRED, OPTIONAL, FIELD_GUIDE, HHAX_GUIDE, template_csv, hhax_template_csv
from billguard.ingest import prepare, detect_columns
from billguard.report import build_html_report

st.set_page_config(page_title="BillGuard Pro", layout="wide")
st.title("BillGuard Pro: open billing integrity screening")
st.caption("Flags are leads for human review, not proof of fraud. Use de-identified data only.")

st.markdown("""
**BillGuard Pro** is a free, open-source screening tool for home care agencies and Medicaid managed care plans.
It cross-checks visit records you already have (clock-in and clock-out times, billed hours, authorizations) to find billing
problems **before claims are paid or audited**, and explains every flag in plain language.
""")
w1, w2, w3 = st.columns(3)
with w1:
    st.markdown("##### What it checks")
    st.markdown("""
- Billed hours above clocked hours
- Billed above authorization
- Overlapping or duplicate visits
- Impossible travel between visits
- Excessive daily hours
- Heavy manual time entry
- Identical clock times, GPS mismatches
- Statistical outliers (anomaly model)
""")
with w2:
    st.markdown("##### What you get")
    st.markdown("""
- Every visit ranked by risk score (0 to 100)
- High, Medium or Low review priority
- Estimated dollars at risk
- A plain-language reason for each flag
- A suggested first step for the reviewer
- A shareable report with charts, plus a CSV
""")
with w3:
    st.markdown("##### Good to know")
    st.markdown("""
- Your data stays in your browser. Nothing is uploaded.
- Flags are leads for human review, **not proof of fraud**.
- No names, addresses or Medicaid IDs needed.
- Sample data here is synthetic, so its numbers are a demo, not real-world accuracy.
""")

with st.expander("Privacy and data guidance", expanded=False):
    st.markdown("""
- Do **not** upload names, addresses, birth dates, Medicaid IDs or diagnoses. Use your own pseudonymous IDs.
- In this web version your file is processed inside your own browser. It is not sent to any server.
- For extra assurance, run the app on your own computer from the GitHub repository.
""")

st.markdown("### How it works")
s1, s2, s3 = st.columns(3)
s1.markdown("**1. Get the template**  \nDownload the CSV template below and paste in your visit data (one row per visit).")
s2.markdown("**2. Upload your file**  \nChoose *Upload my CSV*. If your headers differ, you can match them on screen.")
s3.markdown("**3. Review the report**  \nSee ranked flags, charts and suggested next steps. Download the report to share.")

with st.expander("Templates and field guide (start here)", expanded=True):
    st.markdown("**Using HHAeXchange?** Export your visits and upload the file as it is. BillGuard recognizes HHAeXchange headers "
                "(Visit Start Time, Visit End Time, EVV Start Time, Billed Hours, Caregiver Code, Patient ID and more). "
                "Or download a template below.")
    d1, d2 = st.columns(2)
    d1.download_button("Download HHAeXchange-style template", hhax_template_csv(), "billguard_template_hhaexchange.csv", mime="text/csv")
    d2.download_button("Download plain template", template_csv(), "billguard_template.csv", mime="text/csv")
    st.caption("Each template has three fictional example rows. Delete them and paste your own data. Use your own codes, never names or Medicaid IDs.")
    st.markdown("**What BillGuard needs**")
    st.table(pd.DataFrame(FIELD_GUIDE, columns=["Column", "Needed?", "What it means", "Format", "Example"]))
    st.markdown("**Where to find it in HHAeXchange**")
    st.table(pd.DataFrame(HHAX_GUIDE, columns=["HHAeXchange column", "BillGuard column", "Note"]))
    st.caption("Names follow HHAeXchange's published export and import layouts. Reports in your account may label columns slightly differently. "
               "Anything not matched automatically can be chosen on screen. If you have no EVV method column, BillGuard works it out: "
               "EVV when the EVV times match the visit times, IVR when only a clock-in phone number exists, otherwise MANUAL.")

src = st.radio("Data source", ["Try sample data (synthetic)", "Upload my CSV"], horizontal=True)
df = None
raw = None
rate = None
if src.startswith("Try"):
    df = generate().drop(columns=["truth"])
    st.info("Using fully synthetic data with planted fraud patterns.")
else:
    st.caption("Upload your HHAeXchange export or the template. Matching happens in your browser.")
    up = st.file_uploader("CSV file", type=["csv"])
    if up:
        raw = pd.read_csv(up)
        auto = detect_columns(raw)
        _, probe = prepare(raw)
        if probe["hhaexchange"]:
            st.success("HHAeXchange-style export recognized.")
        with st.expander("Column matching (check it, change it if needed)", expanded=bool(probe["missing_required"])):
            opts = [""] + list(raw.columns)
            mp = {}
            for canon in REQUIRED + OPTIONAL:
                cur = auto.get(canon, "")
                mp[canon] = st.selectbox(f"{canon}" + ("" if canon in REQUIRED else " (optional)"), opts,
                                         index=opts.index(cur) if cur in opts else 0, key="m_" + canon)
        df, info = prepare(raw, mp)
        for n in info["notes"]:
            st.caption("Note: " + n)
        if info["missing_required"]:
            st.warning("Still needed: " + ", ".join(info["missing_required"]) + ". Pick the matching columns above.")
            st.stop()
        if not mp.get("hourly_rate"):
            rate = st.number_input("Typical hourly billing rate in dollars (optional, used to estimate dollars at risk)", min_value=0.0, value=0.0, step=1.0) or None

if df is not None:
    try:
        flags, s = run_screening(df, default_rate=rate)
    except ValueError as e:
        st.error(str(e)); st.stop()
    c = st.columns(5)
    c[0].metric("Records screened", f"{s['records_screened']:,}")
    c[1].metric("Flagged", f"{s['records_flagged']:,}", f"{s['pct_flagged']}%")
    c[2].metric("Caregivers flagged", s["caregivers_flagged"])
    c[3].metric("Dollars at risk", f"${s['dollars_at_risk']:,.0f}" if s["dollars_estimated"] else "n/a")
    c[4].metric("Rows skipped (invalid)", s["rows_dropped_invalid"])
    if s["skipped_checks"]:
        st.info("Checks not run because the data had no matching column: " + ", ".join(s["skipped_checks"]))
    if not s["dollars_estimated"]:
        st.info("Dollar estimates need a billing rate. Enter a typical hourly rate above to see them.")
    st.subheader("Ranked flags")
    try:
        st.dataframe(flags, width="stretch", height=420)
    except TypeError:
        st.dataframe(flags, use_container_width=True, height=420)
    st.download_button("Download flagged records (CSV)", flags.to_csv(index=False), "billguard_flags.csv")
    st.download_button("Download report (HTML)", build_html_report(flags, s, synthetic=src.startswith("Try")), "billguard_report.html")
    st.subheader("Charts")
    g1, g2 = st.columns(2)
    with g1:
        st.caption("Review priority")
        st.bar_chart(flags.priority.value_counts().reindex(["High", "Medium", "Low"]).fillna(0))
        st.caption("Flagged visits by day")
        st.bar_chart(pd.to_datetime(flags.clock_in).dt.date.value_counts().sort_index())
    with g2:
        st.caption("Issues found (visits per rule)")
        st.bar_chart(flags.rules.str.split(", ").explode().value_counts())
        if s["dollars_estimated"]:
            st.caption("Top caregiver codes by dollars at risk")
            top = flags.groupby("caregiver_id").dollars_at_risk.sum().sort_values(ascending=False)
            st.bar_chart(top[top > 0].head(8))
        else:
            st.caption("Top caregiver codes by flagged visits")
            st.bar_chart(flags.caregiver_id.value_counts().head(8))
