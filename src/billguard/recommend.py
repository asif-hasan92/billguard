"""Turns flags into suggested next steps for a human reviewer. Suggestions only, never accusations."""
ACTIONS = {
    "BILLED_OVER_CLOCKED": "Compare billed hours with the EVV record; correct the claim before submission or review for refund.",
    "BILLED_OVER_AUTHORIZED": "Check the authorization on file; bill only authorized units or request an authorization update.",
    "OVERLAPPING_VISITS": "Request supporting documentation and speak with the caregiver and supervisor about both visits.",
    "IMPOSSIBLE_TRAVEL": "Review travel time between the two visits and confirm both clock events with the supervisor.",
    "EXCESSIVE_DAILY_HOURS": "Verify the caregiver's schedule for that day and confirm hours worked is realistic and compliant.",
    "HIGH_MANUAL_EDITS": "Audit this caregiver's manual entries and retrain on EVV use; require supervisor approval for edits.",
    "DUPLICATE_VISIT": "Hold payment and verify whether the visit occurred once; remove duplicates before billing.",
    "IDENTICAL_TIMES": "Spot check with the patient or supervisor; identical times across many visits can indicate copied entries.",
    "GPS_MISMATCH": "Confirm where the clock event happened; check the patient address on file.",
    "ANOMALY_ONLY": "No specific rule was broken, but the visit is unusual compared with the rest; review manually.",
}


def priority(score: float) -> str:
    return "High" if score >= 70 else "Medium" if score >= 40 else "Low"


def actions_for(rules: str) -> str:
    seen = [ACTIONS[r] for r in rules.split(", ") if r in ACTIONS]
    return " | ".join(seen)
