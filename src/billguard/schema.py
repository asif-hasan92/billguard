"""Input schema. No names, addresses, birth dates or Medicaid IDs are needed."""
import pandas as pd

REQUIRED = ["visit_id", "caregiver_id", "patient_id", "clock_in", "clock_out", "billed_hours"]
OPTIONAL = ["clock_method", "gps_match", "authorized_hours", "hourly_rate"]
ALL_COLUMNS = REQUIRED + OPTIONAL
CLOCK_METHODS = {"EVV", "IVR", "MANUAL"}
CHECK_NEEDS = {  # optional column -> check that is skipped without it
    "authorized_hours": "BILLED_OVER_AUTHORIZED",
    "clock_method": "HIGH_MANUAL_EDITS",
    "gps_match": "GPS_MISMATCH",
}


def apply_mapping(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    """mapping: {required_name: your_column_name}. Lets agencies keep their own headers."""
    return df.rename(columns={v: k for k, v in mapping.items() if v in df.columns})


def validate_and_clean(df: pd.DataFrame, default_rate=None) -> pd.DataFrame:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    d = df.copy()
    for c in OPTIONAL:
        if c not in d.columns:
            d[c] = pd.NA
    d["clock_in"] = pd.to_datetime(d["clock_in"], errors="coerce")
    d["clock_out"] = pd.to_datetime(d["clock_out"], errors="coerce")
    cm = d["clock_method"].astype("object").where(d["clock_method"].notna(), "UNKNOWN").astype(str).str.upper().str.strip()
    d["clock_method"] = cm.replace({"": "UNKNOWN", "NAN": "UNKNOWN", "NONE": "UNKNOWN", "<NA>": "UNKNOWN"})
    d["gps_match"] = d["gps_match"].astype(str).str.upper().str.strip().str[0].map(
        {"Y": True, "T": True, "1": True, "N": False, "F": False, "0": False})
    for c in ["billed_hours", "authorized_hours", "hourly_rate"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    if default_rate:
        d["hourly_rate"] = d["hourly_rate"].fillna(float(default_rate))
    rate_known = bool(d["hourly_rate"].notna().any())
    d["hourly_rate"] = d["hourly_rate"].fillna(0.0)
    bad = d[["clock_in", "clock_out", "billed_hours"]].isna().any(axis=1)
    bad |= d["clock_out"] <= d["clock_in"]
    dropped = int(bad.sum())
    d = d[~bad].reset_index(drop=True)
    d["clocked_hours"] = (d["clock_out"] - d["clock_in"]).dt.total_seconds() / 3600
    d["visit_day"] = d["clock_in"].dt.date
    skipped = []
    if d["authorized_hours"].isna().all():
        skipped.append("BILLED_OVER_AUTHORIZED")
    if (d["clock_method"] == "UNKNOWN").all():
        skipped.append("HIGH_MANUAL_EDITS")
    if d["gps_match"].isna().all():
        skipped.append("GPS_MISMATCH")
    d.attrs.update(dropped_rows=dropped, skipped_checks=skipped, rate_known=rate_known)
    return d


# ---- Template and field guide (shown in the app so users know exactly what to upload) ----
FIELD_GUIDE = [
    ("visit_id", "Required", "Unique ID of the visit or schedule", "Text", "V000123"),
    ("caregiver_id", "Required", "Your own code for the caregiver, not a name or SSN", "Text", "C017"),
    ("patient_id", "Required", "Your own code for the patient, not a name or Medicaid ID", "Text", "P0452"),
    ("clock_in", "Required", "Actual visit start", "Date and time", "2026-01-05 09:00"),
    ("clock_out", "Required", "Actual visit end", "Date and time", "2026-01-05 13:00"),
    ("billed_hours", "Required", "Hours on the claim or invoice", "Number", "4.0"),
    ("authorized_hours", "Optional", "Hours authorized for the visit. Without it, the authorization check is skipped", "Number", "5.0"),
    ("hourly_rate", "Optional", "Billing rate per hour. Without it, enter a typical rate on screen to estimate dollars", "Number", "19.00"),
    ("clock_method", "Optional", "How the visit was recorded. Without it, the manual-entry check is skipped", "EVV, IVR or MANUAL", "EVV"),
    ("gps_match", "Optional", "Did the clock location match the patient address? Without it, the GPS check is skipped", "Y or N", "Y"),
]

# What each column is usually called in HHAeXchange (from HHAeXchange's published export and import layouts)
HHAX_GUIDE = [
    ("Visit ID / Schedule ID", "visit_id", "Visit ID or Schedule ID"),
    ("Caregiver Code / Caregiver ID", "caregiver_id", "Use the code, not the caregiver name"),
    ("Patient ID / Admission ID", "patient_id", "Use the ID, not the patient name or Medicaid ID"),
    ("Visit Start Time", "clock_in", "Format YYYY-MM-DD HH:MM"),
    ("Visit End Time", "clock_out", "Format YYYY-MM-DD HH:MM"),
    ("Billed Hours / Billable Hours", "billed_hours", "From the Billed/Processed Visits export or billing report"),
    ("EVV Start Time, EVV End Time, Clock-In Phone Number", "clock_method", "Used to work out EVV, IVR or MANUAL (see below)"),
    ("Authorized Hours", "authorized_hours", "From the Patient Authorizations export; optional"),
    ("Bill Rate", "hourly_rate", "Optional"),
]

_TEMPLATE_ROWS = [
    ["V000001", "C001", "P0001", "2026-01-05 09:00", "2026-01-05 13:00", "4.0", "5.0", "19.00", "EVV", "Y"],
    ["V000002", "C001", "P0002", "2026-01-05 14:00", "2026-01-05 17:30", "3.5", "4.0", "19.00", "IVR", "Y"],
    ["V000003", "C002", "P0003", "2026-01-05 08:30", "2026-01-05 12:30", "6.0", "5.0", "19.00", "MANUAL", "N"],
]


def template_csv() -> str:
    """Ready-to-fill CSV in BillGuard column order (three fictional example rows; delete them)."""
    import io, csv
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(ALL_COLUMNS_ORDER)
    w.writerows(_TEMPLATE_ROWS)
    return buf.getvalue()


ALL_COLUMNS_ORDER = ["visit_id", "caregiver_id", "patient_id", "clock_in", "clock_out",
                     "billed_hours", "authorized_hours", "hourly_rate", "clock_method", "gps_match"]


HHAX_TEMPLATE_HEADERS = ["Visit ID", "Caregiver Code", "Patient ID", "Schedule Start Time", "Schedule End Time",
                         "Visit Start Time", "Visit End Time", "EVV Start Time", "EVV End Time",
                         "Billed Hours", "Authorized Hours", "Bill Rate"]
_HHAX_ROWS = [
    ["V000001", "C001", "P0001", "2026-01-05 09:00", "2026-01-05 13:00", "2026-01-05 09:02", "2026-01-05 13:01", "2026-01-05 09:02", "2026-01-05 13:01", "4.0", "5.0", "19.00"],
    ["V000002", "C001", "P0002", "2026-01-05 14:00", "2026-01-05 17:30", "2026-01-05 14:00", "2026-01-05 17:30", "", "", "3.5", "4.0", "19.00"],
    ["V000003", "C002", "P0003", "2026-01-05 08:30", "2026-01-05 12:30", "2026-01-05 08:30", "2026-01-05 14:30", "2026-01-05 08:41", "2026-01-05 12:29", "6.0", "5.0", "19.00"],
]


def hhax_template_csv() -> str:
    """Template that uses HHAeXchange-style headers (auto-matched on upload)."""
    import io, csv
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(HHAX_TEMPLATE_HEADERS)
    w.writerows(_HHAX_ROWS)
    return buf.getvalue()
