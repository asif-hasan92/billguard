"""Smart column matching. Recognizes BillGuard names, HHAeXchange export/report headers, and common variants.

HHAeXchange names below follow HHAeXchange's published EDI export and import layouts (for example
Visit Start Time, Visit End Time, EVV Start Time, EVV End Time, Billed Hours, Caregiver Code, Patient ID).
Screen reports in a given account can label columns a little differently, so unmatched columns can always
be chosen by hand.
"""
import re
import pandas as pd
from .schema import REQUIRED, OPTIONAL


def _norm(x) -> str:
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


# canonical -> header names (normalized when compared), best match first
ALIASES = {
    "visit_id": ["visit_id", "Visit ID", "Schedule ID", "3rd Party Schedule ID", "Visit Key", "Visit Number", "Visit No"],
    "caregiver_id": ["caregiver_id", "Caregiver Code", "Caregiver ID", "Alt Caregiver Code", "Aide ID", "Aide Code",
                     "Employee ID", "Caregiver Number", "Caregiver"],
    "patient_id": ["patient_id", "Patient ID", "Admission ID", "Patient Admission ID", "Patient Number", "Client ID",
                   "Patient Code", "MR Number", "Patient"],
    "clock_in": ["clock_in", "Visit Start Time", "Visit Start", "Actual Start", "Clock In", "Call In", "Time In"],
    "clock_out": ["clock_out", "Visit End Time", "Visit End", "Actual End", "Clock Out", "Call Out", "Time Out"],
    "billed_hours": ["billed_hours", "Billed Hours", "Billable Hours", "Billable Hour", "Total Billed Hours",
                     "Bill Hours", "Adjusted Hours", "Total Hours", "Billed"],
    "authorized_hours": ["authorized_hours", "Authorized Hours", "Authorization Hours", "Auth Hours", "Approved Hours"],
    "hourly_rate": ["hourly_rate", "Bill Rate", "Billing Rate", "Hourly Rate", "Rate"],
    "clock_method": ["clock_method", "Clock Method", "Verification Method", "EVV Method"],
    "gps_match": ["gps_match", "GPS Match", "Location Match", "Clock In GPS Match"],
}
# helper columns used only to derive clock_method
EVV_START = ["EVV Start Time", "EVV Start", "EVV Call In", "EVV In"]
EVV_END = ["EVV End Time", "EVV End", "EVV Call Out", "EVV Out"]
PHONE = ["Clock-In Phone Number", "Clock In Phone Number", "Call In Phone", "Caller ID"]
VISIT_DATE = ["Visit Date", "Schedule Date", "Service Date", "Date of Service"]


def _find(cols, names):
    norm = {_norm(c): c for c in cols}
    for n in names:
        if _norm(n) in norm:
            return norm[_norm(n)]
    return None


def detect_columns(df: pd.DataFrame) -> dict:
    """Return {canonical: source column} for everything we can match, never reusing a source column."""
    used, out = set(), {}
    for canon in REQUIRED + OPTIONAL:
        src = _find([c for c in df.columns if c not in used], ALIASES[canon])
        if src is not None:
            out[canon] = src
            used.add(src)
    return out


def looks_like_hhaexchange(df: pd.DataFrame) -> bool:
    hits = sum(_find(df.columns, ALIASES[k][1:]) is not None for k in ["clock_in", "clock_out", "billed_hours", "caregiver_id"])
    return hits >= 3 or _find(df.columns, EVV_START) is not None


def _parse_time(series, dates):
    """Handles full timestamps, or HH:MM combined with a visit date column."""
    s = series.astype(str).str.strip()
    timeonly = s.str.match(r"^\d{1,2}:\d{2}(:\d{2})?\s*([AaPp][Mm])?$").fillna(False)
    if dates is not None and timeonly.mean() > 0.5:
        return pd.to_datetime(dates.astype(str).str.strip() + " " + s, errors="coerce")
    return pd.to_datetime(series, errors="coerce")


def prepare(df: pd.DataFrame, mapping: dict | None = None):
    """Return (canonical_df, info). mapping overrides auto-detection: {canonical: source column}."""
    auto = detect_columns(df)
    m = {**auto, **{k: v for k, v in (mapping or {}).items() if v}}
    out = pd.DataFrame(index=df.index)
    notes = []
    dcol = _find(df.columns, VISIT_DATE)
    dates = df[dcol] if dcol else None
    for canon in REQUIRED + OPTIONAL:
        if canon in m:
            out[canon] = df[m[canon]]
    if "clock_in" in out:
        out["clock_in"] = _parse_time(out["clock_in"], dates)
    if "clock_out" in out:
        out["clock_out"] = _parse_time(out["clock_out"], dates)
        if "clock_in" in out:   # visit crossing midnight with time-only values
            cross = out.clock_out.notna() & out.clock_in.notna() & (out.clock_out < out.clock_in) \
                    & ((out.clock_in - out.clock_out) < pd.Timedelta(hours=12))
            out.loc[cross, "clock_out"] += pd.Timedelta(days=1)
    if "visit_id" not in out:
        out["visit_id"] = [f"ROW{i+1:06d}" for i in range(len(df))]
        notes.append("No visit ID column found; row numbers were used as visit IDs.")
    # derive clock_method from EVV columns when no method column exists
    if "clock_method" not in out:
        es, ee, ph = _find(df.columns, EVV_START), _find(df.columns, EVV_END), _find(df.columns, PHONE)
        if es and "clock_in" in out:
            evv_in = pd.to_datetime(df[es], errors="coerce")
            evv_out = pd.to_datetime(df[ee], errors="coerce") if ee else pd.Series(pd.NaT, index=df.index)
            has_evv = evv_in.notna()
            match_in = (evv_in - out.clock_in).abs() <= pd.Timedelta(minutes=1)
            match_out = ((evv_out - out.clock_out).abs() <= pd.Timedelta(minutes=1)) | evv_out.isna()
            method = pd.Series("MANUAL", index=df.index)
            method[has_evv & match_in & match_out] = "EVV"
            if ph:
                method[~has_evv & df[ph].notna() & (df[ph].astype(str).str.strip() != "")] = "IVR"
            out["clock_method"] = method
            notes.append("Clock method was worked out from the EVV columns: EVV when the EVV times match the visit times, "
                         "IVR when only a clock-in phone number exists, otherwise MANUAL.")
    info = {"matched": m, "notes": notes, "hhaexchange": looks_like_hhaexchange(df),
            "missing_required": [c for c in REQUIRED if c not in out]}
    return out, info
