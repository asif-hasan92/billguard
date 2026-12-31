"""Unsupervised anomaly scoring (Isolation Forest, pure NumPy).
Needs no labeled fraud data and no scikit-learn, so the browser version loads fast."""
import numpy as np
import pandas as pd


def _c(n):
    """Average path length of an unsuccessful BST search (isolation forest normalizer)."""
    if n <= 1:
        return 0.0
    return 2.0 * (np.log(n - 1) + 0.5772156649) - 2.0 * (n - 1) / n


def _build(X, idx, depth, max_depth, rng):
    n = len(idx)
    if depth >= max_depth or n <= 1:
        return ("leaf", n, depth)
    sub = X[idx]
    lo, hi = sub.min(axis=0), sub.max(axis=0)
    cand = np.flatnonzero(hi > lo)
    if len(cand) == 0:
        return ("leaf", n, depth)
    q = rng.choice(cand)
    p = rng.uniform(lo[q], hi[q])
    left = idx[sub[:, q] < p]
    right = idx[sub[:, q] >= p]
    return ("node", q, p,
            _build(X, left, depth + 1, max_depth, rng),
            _build(X, right, depth + 1, max_depth, rng))


def _path(tree, x):
    while tree[0] == "node":
        tree = tree[3] if x[tree[1]] < tree[2] else tree[4]
    return tree[2] + _c(tree[1])


def _forest_scores(X, n_estimators=200, sample_size=256, seed=42):
    rng = np.random.default_rng(seed)
    n = len(X)
    m = min(sample_size, n)
    max_depth = int(np.ceil(np.log2(max(m, 2))))
    total = np.zeros(n)
    for _ in range(n_estimators):
        idx = rng.choice(n, size=m, replace=False)
        tree = _build(X, idx, 0, max_depth, rng)
        total += np.array([_path(tree, x) for x in X])
    avg = total / n_estimators
    return 2.0 ** (-avg / _c(m))     # higher = more anomalous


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
    raw = _forest_scores(f.to_numpy(dtype=float), seed=seed)
    lo, hi = raw.min(), raw.max()
    return pd.Series((raw - lo) / (hi - lo + 1e-9), index=d.index)
