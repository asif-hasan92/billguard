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
    d["gps_match"] = d["gps_match"].astype(str).str.upper().str[0].map({"Y": True, "N": False})
    for c in ["billed_hours", "authorized_hours", "hourly_rate"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    bad = d[["clock_in", "clock_out", "billed_hours", "authorized_hours", "hourly_rate"]].isna().any(axis=1)
    bad |= d["clock_out"] <= d["clock_in"]
    d.attrs["dropped_rows"] = int(bad.sum())
    d = d[~bad].reset_index(drop=True)
    d["clocked_hours"] = (d["clock_out"] - d["clock_in"]).dt.total_seconds() / 3600
    d["visit_day"] = d["clock_in"].dt.date
    return d
