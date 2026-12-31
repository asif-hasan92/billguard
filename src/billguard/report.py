import html
import pandas as pd

DISCLAIMER = ("Flags are leads for human review, not proof of fraud or wrongdoing. "
              "Confirm every flag against source records before taking action.")


def build_html_report(flags: pd.DataFrame, summary: dict, title="BillGuard Pro Screening Report", synthetic=False) -> str:
    esc = html.escape
    rule_counts = flags.rules.str.split(", ").explode().value_counts() if len(flags) else pd.Series(dtype=int)
    cards = "".join(f"<div class='c'><b>{esc(str(v))}</b><span>{esc(k)}</span></div>" for k, v in [
        ("Records screened", f"{summary['records_screened']:,}"), ("Flagged", f"{summary['records_flagged']:,} ({summary['pct_flagged']}%)"),
        ("Caregivers flagged", summary["caregivers_flagged"]), ("Estimated dollars at risk", f"${summary['dollars_at_risk']:,.0f}")])
    rc = "".join(f"<tr><td>{esc(k)}</td><td>{v}</td></tr>" for k, v in rule_counts.items())
    top = flags.head(25)
    rows = "".join(
        f"<tr><td>{esc(str(r.visit_id))}</td><td>{esc(str(r.caregiver_id))}</td><td>{r.risk_score}</td><td>{esc(r.priority)}</td>"
        f"<td>${r.dollars_at_risk:,.0f}</td><td>{esc(r.reasons)}</td><td>{esc(r.recommended_actions)}</td></tr>" for r in top.itertuples())
    note = "<p class='n'><b>Synthetic data.</b> This report was generated from fake data for demonstration.</p>" if synthetic else ""
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>{esc(title)}</title><style>
body{{font-family:Arial,sans-serif;margin:32px;color:#222}} h1{{font-size:22px}} .g{{display:flex;gap:12px;margin:16px 0}}
.c{{border:1px solid #ccc;border-radius:6px;padding:10px 16px}} .c b{{display:block;font-size:20px}} .c span{{font-size:12px;color:#555}}
table{{border-collapse:collapse;width:100%;font-size:12px;margin:12px 0}} td,th{{border:1px solid #ddd;padding:6px;vertical-align:top;text-align:left}}
th{{background:#f3f3f3}} .n,.d{{background:#fff7e0;padding:8px;border-radius:4px;font-size:13px}}</style></head><body>
<h1>{esc(title)}</h1>{note}<p class='d'>{esc(DISCLAIMER)}</p><div class='g'>{cards}</div>
<h2>Flags by rule</h2><table><tr><th>Rule</th><th>Count</th></tr>{rc}</table>
<h2>Top 25 flagged records</h2><table><tr><th>Visit</th><th>Caregiver</th><th>Risk</th><th>Priority</th><th>$ at risk</th><th>Why flagged</th><th>Suggested next step</th></tr>{rows}</table>
</body></html>"""
