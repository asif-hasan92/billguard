"""Input schema. No names, addresses, birth dates or Medicaid IDs are needed."""
import pandas as pd

REQUIRED = ["visit_id", "caregiver_id", "patient_id", "clock_in", "clock_out",
            "clock_method", "gps_match", "billed_hours", "authorized_hours", "hourly_rate"]
CLOCK_METHODS = {"EVV", "IVR", "MANUAL"}


def apply_mapping(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    """mapping: {required_name: your_column_name}. Lets agencies keep their own headers."""
    return df.rename(columns={v: k for k, v in mapping.items() if v in df.columns})


def validate_and_clean(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    d = df.copy()
    d["clock_in"] = pd.to_datetime(d["clock_in"], errors="coerce")
    d["clock_out"] = pd.to_datetime(d["clock_out"], errors="coerce")
    d["clock_method"] = d["clock_method"].astype(str).str.upper().str.strip()
    d["gps_match"] = d["gps_match"].astype(str).str.upper().str.strip().str[0].map(
        {"Y": True, "T": True, "1": True, "N": False, "F": False, "0": False})
    for c in ["billed_hours", "authorized_hours", "hourly_rate"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    bad = d[["clock_in", "clock_out", "billed_hours", "authorized_hours", "hourly_rate"]].isna().any(axis=1)
    bad |= d["clock_out"] <= d["clock_in"]
    d.attrs["dropped_rows"] = int(bad.sum())
    d = d[~bad].reset_index(drop=True)
    d["clocked_hours"] = (d["clock_out"] - d["clock_in"]).dt.total_seconds() / 3600
    d["visit_day"] = d["clock_in"].dt.date
    return d


# ---- Template and field guide (shown in the app so users know exactly what to upload) ----
FIELD_GUIDE = [
    ("visit_id", "Unique ID of the visit or claim line", "Text", "V000123"),
    ("caregiver_id", "Your own code for the caregiver. Not a name or SSN", "Text", "C017"),
    ("patient_id", "Your own code for the patient. Not a name or Medicaid ID", "Text", "P0452"),
    ("clock_in", "Visit start from your EVV or IVR system", "Date and time", "2026-01-05 09:00:00"),
    ("clock_out", "Visit end from your EVV or IVR system", "Date and time", "2026-01-05 13:00:00"),
    ("clock_method", "How the visit was recorded", "EVV, IVR or MANUAL", "EVV"),
    ("gps_match", "Did the clock location match the patient address?", "Y or N", "Y"),
    ("billed_hours", "Hours on the claim or invoice", "Number", "4.0"),
    ("authorized_hours", "Hours authorized for that visit or day", "Number", "5.0"),
    ("hourly_rate", "Billing rate per hour in dollars", "Number", "19.00"),
]

_TEMPLATE_ROWS = [
    ["V000001", "C001", "P0001", "2026-01-05 09:00:00", "2026-01-05 13:00:00", "EVV", "Y", "4.0", "5.0", "19.00"],
    ["V000002", "C001", "P0002", "2026-01-05 14:00:00", "2026-01-05 17:30:00", "IVR", "Y", "3.5", "4.0", "19.00"],
    ["V000003", "C002", "P0003", "2026-01-05 08:30:00", "2026-01-05 12:30:00", "MANUAL", "N", "6.0", "5.0", "19.00"],
]


def template_csv() -> str:
    """A ready-to-fill CSV: header plus three fictional example rows (delete them and paste your own)."""
    import io, csv
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(REQUIRED)
    w.writerows(_TEMPLATE_ROWS)
    return buf.getvalue()
