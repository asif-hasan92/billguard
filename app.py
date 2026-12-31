import sys, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
import pandas as pd
import streamlit as st
from billguard import run_screening
from billguard.synth import generate
from billguard.schema import REQUIRED, apply_mapping
from billguard.report import build_html_report

st.set_page_config(page_title="BillGuard Pro", layout="wide")
st.title("BillGuard Pro: open billing integrity screening")
st.caption("Flags are leads for human review, not proof of fraud. Use de-identified data only.")

with st.expander("Privacy and data guidance", expanded=False):
    st.markdown("""
- Do **not** upload names, addresses, birth dates, Medicaid IDs or diagnoses. Use your own pseudonymous IDs.
- The file is processed in memory in this session. This demo does not save uploads.
- For real data, run this app on your own computer from the GitHub repository so nothing leaves your machine.
""")
    st.write("Required columns:", ", ".join(REQUIRED))

src = st.radio("Data source", ["Try sample data (synthetic)", "Upload my CSV"], horizontal=True)
df = None
if src.startswith("Try"):
    df = generate().drop(columns=["truth"])
    st.info("Using fully synthetic data with planted fraud patterns.")
else:
    up = st.file_uploader("CSV file", type=["csv"])
    if up:
        df = pd.read_csv(up)

if df is not None and not src.startswith("Try"):
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        st.warning("Some required columns were not found. Match them to your own column names:")
        opts = [""] + list(df.columns)
        mp = {m: st.selectbox(m, opts, key=m) for m in missing}
        if any(not v for v in mp.values()):
            st.stop()
        df = apply_mapping(df, mp)

if df is not None:
    try:
        flags, s = run_screening(df)
    except ValueError as e:
        st.error(str(e)); st.stop()
    c = st.columns(5)
    c[0].metric("Records screened", f"{s['records_screened']:,}")
    c[1].metric("Flagged", f"{s['records_flagged']:,}", f"{s['pct_flagged']}%")
    c[2].metric("Caregivers flagged", s["caregivers_flagged"])
    c[3].metric("Dollars at risk", f"${s['dollars_at_risk']:,.0f}")
    c[4].metric("Rows skipped (invalid)", s["rows_dropped_invalid"])
    st.subheader("Ranked flags")
    try:
        st.dataframe(flags, width="stretch", height=420)
    except TypeError:
        st.dataframe(flags, use_container_width=True, height=420)
    st.download_button("Download flagged records (CSV)", flags.to_csv(index=False), "billguard_flags.csv")
    st.download_button("Download report (HTML)", build_html_report(flags, s, synthetic=src.startswith("Try")), "billguard_report.html")
    st.subheader("Flags by rule")
    st.bar_chart(flags.rules.str.split(", ").explode().value_counts())
