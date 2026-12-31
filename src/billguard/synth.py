"""Synthetic data with planted fraud patterns. 100% fake, contains no real people."""
import numpy as np
import pandas as pd


def generate(n_caregivers=40, n_patients=120, days=28, seed=7, plant=True):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2026-01-05")
    pats = [f"P{str(i).zfill(4)}" for i in range(n_patients)]
    cgs = [f"C{str(i).zfill(3)}" for i in range(n_caregivers)]
    assigned = {c: rng.choice(pats, 3, replace=False) for c in cgs}
    rows, vid = [], 0
    for c in cgs:
        rate = float(rng.choice([18.5, 19.0, 20.0]))
        for day in range(days):
            if (start + pd.Timedelta(days=day)).weekday() >= 5 and rng.random() < 0.7:
                continue
            h0 = 8 + rng.integers(0, 3)
            for p in rng.choice(assigned[c], rng.integers(1, 3), replace=False):
                dur = float(rng.choice([2, 3, 4, 4, 5]))
                cin = start + pd.Timedelta(days=day, hours=int(h0), minutes=int(rng.integers(-12, 13)))
                cout = cin + pd.Timedelta(hours=dur, minutes=int(rng.integers(-8, 9)))
                clocked = (cout - cin).total_seconds() / 3600
                rows.append(dict(visit_id=f"V{vid:06d}", caregiver_id=c, patient_id=p, clock_in=cin, clock_out=cout,
                                 clock_method=rng.choice(["EVV", "IVR", "MANUAL"], p=[.7, .25, .05]),
                                 gps_match="Y" if rng.random() > 0.02 else "N",
                                 billed_hours=round(clocked * 2) / 2, authorized_hours=dur + 1, hourly_rate=rate, truth=""))
                h0 += int(dur) + 1; vid += 1
    d = pd.DataFrame(rows)
    if plant:
        def mark(idx, label):
            d.loc[idx, "truth"] = d.loc[idx, "truth"].where(d.loc[idx, "truth"] != "", label)
        # 1) inflated billing: C001 and C002 bill about 1.5h more than clocked
        for c in ["C001", "C002"]:
            idx = d[d.caregiver_id == c].sample(frac=0.6, random_state=1).index
            d.loc[idx, "billed_hours"] = (d.loc[idx, "clocked_hours"] if "clocked_hours" in d else
                                          (d.loc[idx, "clock_out"] - d.loc[idx, "clock_in"]).dt.total_seconds() / 3600) + 1.5
            mark(idx, "inflated")
        # 2) heavy manual entry: C003
        idx = d[d.caregiver_id == "C003"].sample(frac=0.7, random_state=2).index
        d.loc[idx, "clock_method"] = "MANUAL"; mark(idx, "manual")
        # 3) identical times: C004 and GPS mismatches
        idx = d[d.caregiver_id == "C004"].index
        d.loc[idx, "clock_out"] = d.loc[idx, "clock_in"].dt.normalize() + pd.Timedelta(hours=13)
        d.loc[idx, "clock_in"] = d.loc[idx, "clock_in"].dt.normalize() + pd.Timedelta(hours=9)
        d.loc[idx, "billed_hours"] = 4.0; mark(idx, "identical")
        idx = d[d.caregiver_id == "C005"].sample(frac=0.5, random_state=3).index
        d.loc[idx, "gps_match"] = "N"; mark(idx, "gps")
        # 4) overlapping visits: copy 15 visits of C006 to different patients at the same time
        src = d[d.caregiver_id == "C006"].head(15).copy()
        src["patient_id"] = "P9999"; src["visit_id"] = [f"V9{i:05d}" for i in range(len(src))]; src["truth"] = "overlap"
        d = pd.concat([d, src], ignore_index=True)
        # 5) duplicates: repeat 10 visits of C007
        dup = d[d.caregiver_id == "C007"].head(10).copy()
        dup["visit_id"] = [f"V8{i:05d}" for i in range(len(dup))]; dup["truth"] = "duplicate"
        d = pd.concat([d, dup], ignore_index=True)
    return d
