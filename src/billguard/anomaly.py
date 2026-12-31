"""Unsupervised anomaly scoring (Isolation Forest). Needs no labeled fraud data."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def anomaly_scores(d: pd.DataFrame, contamination=0.03, seed=42) -> pd.Series:
    if len(d) < 30:
        return pd.Series(0.0, index=d.index)
    cg = d.groupby("caregiver_id")
    f = pd.DataFrame({
        "clocked": d.clocked_hours,
        "billed": d.billed_hours,
        "ratio": d.billed_hours / d.clocked_hours.clip(lower=0.25),
        "start_hour": d.clock_in.dt.hour + d.clock_in.dt.minute / 60,
        "manual": (d.clock_method == "MANUAL").astype(int),
        "gps_bad": (d.gps_match == False).astype(int),  # noqa: E712
        "cg_visits_per_day": cg.visit_id.transform("size") / cg.visit_day.transform("nunique"),
        "cg_mean_ratio": (d.billed_hours / d.clocked_hours.clip(lower=0.25)).groupby(d.caregiver_id).transform("mean"),
    }).fillna(0)
    model = IsolationForest(n_estimators=200, contamination=contamination, random_state=seed)
    model.fit(f)
    raw = -model.score_samples(f)               # higher = more anomalous
    lo, hi = raw.min(), raw.max()
    return pd.Series((raw - lo) / (hi - lo + 1e-9), index=d.index)
