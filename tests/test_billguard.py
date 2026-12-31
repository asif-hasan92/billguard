import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from billguard import run_screening
from billguard.synth import generate


def test_detects_planted_patterns():
    full = generate()
    flags, summary = run_screening(full.drop(columns=["truth"]))
    flagged = set(flags.visit_id)
    truth = full[full.truth != ""]
    recall = truth.visit_id.isin(flagged).mean()
    clean = full[full.truth == ""]
    fpr = clean.visit_id.isin(flagged).mean()
    print(f"recall on planted={recall:.2f}  flag rate on clean={fpr:.3f}  summary={summary}")
    assert recall > 0.80
    assert fpr < 0.10


def test_missing_columns_raise():
    import pandas as pd, pytest
    with pytest.raises(ValueError):
        run_screening(pd.DataFrame({"a": [1]}))


def test_recommendations_and_report():
    from billguard.report import build_html_report
    full = generate()
    flags, summary = run_screening(full.drop(columns=["truth"]))
    assert (flags.recommended_actions != "").all()
    assert set(flags.priority) <= {"High", "Medium", "Low"}
    assert "not proof" in build_html_report(flags, summary)


def test_column_mapping():
    from billguard.schema import apply_mapping
    full = generate().drop(columns=["truth"])
    renamed = full.rename(columns={"caregiver_id": "AideID"})
    fixed = apply_mapping(renamed, {"caregiver_id": "AideID"})
    assert "caregiver_id" in fixed.columns
