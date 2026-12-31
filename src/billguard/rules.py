"""Rule checks. Each returns a DataFrame: visit_id, rule, weight, reason, dollars."""
import pandas as pd
import numpy as np

DEFAULTS = dict(
    over_clocked_tol=0.25,        # hours of tolerance
    over_auth_tol=0.01,
    min_gap_minutes=5,            # back-to-back visits at different patients
    max_daily_hours=16.0,
    manual_rate_threshold=0.40,
    manual_min_visits=5,
    identical_share=0.60,
    identical_min_visits=6,
)
WEIGHTS = {"BILLED_OVER_CLOCKED": 0.45, "BILLED_OVER_AUTHORIZED": 0.35, "OVERLAPPING_VISITS": 0.55,
           "IMPOSSIBLE_TRAVEL": 0.30, "EXCESSIVE_DAILY_HOURS": 0.40, "HIGH_MANUAL_EDITS": 0.25,
           "DUPLICATE_VISIT": 0.60, "IDENTICAL_TIMES": 0.30, "GPS_MISMATCH": 0.25}


def _out(ids, rule, reasons, dollars):
    return pd.DataFrame({"visit_id": list(ids), "rule": rule, "weight": WEIGHTS[rule],
                         "reason": list(reasons), "dollars": list(dollars)})


def billed_over_clocked(d, p):
    m = d[(d.billed_hours - d.clocked_hours) > p["over_clocked_tol"]]
    gap = m.billed_hours - m.clocked_hours
    return _out(m.visit_id, "BILLED_OVER_CLOCKED",
                [f"Billed {b:.1f}h but clocked {c:.1f}h ({g:.1f}h gap)" for b, c, g in zip(m.billed_hours, m.clocked_hours, gap)],
                gap * m.hourly_rate)


def billed_over_authorized(d, p):
    m = d[d.billed_hours > d.authorized_hours + p["over_auth_tol"]]
    gap = m.billed_hours - m.authorized_hours
    return _out(m.visit_id, "BILLED_OVER_AUTHORIZED",
                [f"Billed {b:.1f}h, authorized only {a:.1f}h" for b, a in zip(m.billed_hours, m.authorized_hours)],
                gap * m.hourly_rate)


def overlapping_visits(d, p):
    rows = []
    for cg, g in d.sort_values("clock_in").groupby("caregiver_id"):
        g = g.reset_index(drop=True)
        for i in range(len(g) - 1):
            a, b = g.iloc[i], g.iloc[i + 1]
            if b.clock_in < a.clock_out and b.patient_id != a.patient_id:
                for r, o in ((a, b), (b, a)):
                    rows.append((r.visit_id, f"Overlaps visit {o.visit_id} at a different patient", r.billed_hours * r.hourly_rate))
    return _out([r[0] for r in rows], "OVERLAPPING_VISITS", [r[1] for r in rows], [r[2] for r in rows])


def impossible_travel(d, p):
    rows = []
    for cg, g in d.sort_values("clock_in").groupby("caregiver_id"):
        g = g.reset_index(drop=True)
        for i in range(len(g) - 1):
            a, b = g.iloc[i], g.iloc[i + 1]
            gap = (b.clock_in - a.clock_out).total_seconds() / 60
            if 0 <= gap < p["min_gap_minutes"] and b.patient_id != a.patient_id:
                rows.append((b.visit_id, f"Started {gap:.0f} min after leaving a different patient", 0.0))
    return _out([r[0] for r in rows], "IMPOSSIBLE_TRAVEL", [r[1] for r in rows], [r[2] for r in rows])


def excessive_daily_hours(d, p):
    tot = d.groupby(["caregiver_id", "visit_day"]).clocked_hours.transform("sum")
    m = d[tot > p["max_daily_hours"]]
    t = tot[m.index]
    return _out(m.visit_id, "EXCESSIVE_DAILY_HOURS",
                [f"Caregiver logged {x:.1f}h that day" for x in t], [0.0] * len(m))


def high_manual_edits(d, p):
    g = d.groupby("caregiver_id").agg(n=("visit_id", "size"), man=("clock_method", lambda s: (s == "MANUAL").mean()))
    bad = g[(g.n >= p["manual_min_visits"]) & (g.man > p["manual_rate_threshold"])]
    m = d[d.caregiver_id.isin(bad.index) & (d.clock_method == "MANUAL")]
    return _out(m.visit_id, "HIGH_MANUAL_EDITS",
                [f"Manual entry; {bad.man[c]:.0%} of this caregiver's visits are manual" for c in m.caregiver_id],
                [0.0] * len(m))


def duplicate_visits(d, p):
    key = ["caregiver_id", "patient_id", "clock_in"]
    m = d[d.duplicated(key, keep=False)]
    first = ~m.duplicated(key, keep="first")
    m = m[~first]  # flag the repeats
    return _out(m.visit_id, "DUPLICATE_VISIT", ["Same caregiver, patient and start time already billed"] * len(m),
                m.billed_hours * m.hourly_rate)


def identical_times(d, p):
    rows = []
    d = d.assign(t_in=d.clock_in.dt.strftime("%H:%M"), t_out=d.clock_out.dt.strftime("%H:%M"))
    for cg, g in d.groupby("caregiver_id"):
        if len(g) < p["identical_min_visits"]:
            continue
        top = g.groupby(["t_in", "t_out"]).size().sort_values(ascending=False)
        share = top.iloc[0] / len(g)
        if share >= p["identical_share"]:
            ti, to = top.index[0]
            for v in g[(g.t_in == ti) & (g.t_out == to)].visit_id:
                rows.append((v, f"{share:.0%} of this caregiver's visits have identical times ({ti} to {to})"))
    return _out([r[0] for r in rows], "IDENTICAL_TIMES", [r[1] for r in rows], [0.0] * len(rows))


def gps_mismatch(d, p):
    m = d[d.gps_match == False]  # noqa: E712
    return _out(m.visit_id, "GPS_MISMATCH", ["Clock in location did not match patient address"] * len(m), [0.0] * len(m))


ALL_RULES = [billed_over_clocked, billed_over_authorized, overlapping_visits, impossible_travel,
             excessive_daily_hours, high_manual_edits, duplicate_visits, identical_times, gps_mismatch]


def run_rules(d, params=None):
    p = {**DEFAULTS, **(params or {})}
    parts = [f(d, p) for f in ALL_RULES]
    parts = [x for x in parts if len(x)]
    if not parts:
        return pd.DataFrame(columns=["visit_id", "rule", "weight", "reason", "dollars"])
    return pd.concat(parts, ignore_index=True)
