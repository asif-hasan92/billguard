import pandas as pd
from .schema import validate_and_clean
from .rules import run_rules
from .anomaly import anomaly_scores
from .recommend import priority, actions_for


def run_screening(df: pd.DataFrame, params=None, flag_threshold=0.30, default_rate=None):
    """Returns (flags, summary). flags: one row per flagged visit, ranked by risk."""
    d = validate_and_clean(df, default_rate=default_rate)
    hits = run_rules(d, params)
    d["anomaly"] = anomaly_scores(d)

    if len(hits):
        g = hits.groupby("visit_id")
        agg = pd.DataFrame({
            "rules": g.rule.apply(lambda s: ", ".join(sorted(set(s)))),
            "reasons": g.reason.apply(lambda s: "; ".join(dict.fromkeys(s))),
            "rule_risk": g.weight.apply(lambda w: 1 - (1 - w).prod()),
            "dollars_at_risk": g.dollars.max(),   # max, not sum: avoids double counting one visit
        }).reset_index()
    else:
        agg = pd.DataFrame(columns=["visit_id", "rules", "reasons", "rule_risk", "dollars_at_risk"])

    out = d.merge(agg, on="visit_id", how="left")
    out["rule_risk"] = out.rule_risk.fillna(0.0)
    out["dollars_at_risk"] = out.dollars_at_risk.fillna(0.0)
    out["rules"] = out.rules.fillna("")
    out["reasons"] = out.reasons.fillna("")
    out["risk_score"] = (100 * (1 - (1 - out.rule_risk) * (1 - 0.35 * out.anomaly))).round(1)
    # Anomaly-only flags (no rule fired) get an explicit, honest reason
    only_anom = (out.rules == "") & (out.anomaly >= 0.85)
    out.loc[only_anom, "reasons"] = "Statistically unusual compared with other visits (no specific rule broken); review manually"
    out.loc[only_anom, "rules"] = "ANOMALY_ONLY"
    flagged = out[(out.rules != "")].sort_values("risk_score", ascending=False).reset_index(drop=True)
    flagged["priority"] = flagged.risk_score.map(priority)
    flagged["recommended_actions"] = flagged.rules.map(actions_for)

    summary = {
        "records_screened": int(len(out)),
        "rows_dropped_invalid": int(d.attrs.get("dropped_rows", 0)),
        "records_flagged": int(len(flagged)),
        "pct_flagged": round(100 * len(flagged) / max(len(out), 1), 1),
        "dollars_at_risk": round(float(flagged.dollars_at_risk.sum()), 2),
        "caregivers_flagged": int(flagged.caregiver_id.nunique()),
        "skipped_checks": list(d.attrs.get("skipped_checks", [])),
        "dollars_estimated": bool(d.attrs.get("rate_known", True)),
    }
    cols = ["visit_id", "caregiver_id", "patient_id", "clock_in", "clock_out", "clock_method",
            "billed_hours", "clocked_hours", "authorized_hours", "risk_score", "priority", "dollars_at_risk", "rules", "reasons", "recommended_actions"]
    return flagged[cols], summary
