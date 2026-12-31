"""Command line runner. Works offline. Your data never leaves your computer.
  python run.py --demo
  python run.py --input my_visits.csv [--map mapping.json] [--out results]
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
import pandas as pd
from billguard import run_screening
from billguard.schema import apply_mapping
from billguard.report import build_html_report
from billguard.synth import generate

ap = argparse.ArgumentParser()
ap.add_argument("--input"); ap.add_argument("--map"); ap.add_argument("--out", default="results")
ap.add_argument("--demo", action="store_true", help="use built-in synthetic data")
a = ap.parse_args()
if a.demo:
    df = generate().drop(columns=["truth"])
elif a.input:
    df = pd.read_csv(a.input)
    if a.map:
        df = apply_mapping(df, json.load(open(a.map)))
else:
    ap.error("give --demo or --input FILE.csv")
flags, summary = run_screening(df)
out = Path(a.out); out.mkdir(exist_ok=True)
flags.to_csv(out / "flagged_records.csv", index=False)
(out / "summary.json").write_text(json.dumps(summary, indent=2))
(out / "report.html").write_text(build_html_report(flags, summary, synthetic=a.demo), encoding="utf-8")
print(json.dumps(summary, indent=2)); print(f"Saved to {out.resolve()}")
