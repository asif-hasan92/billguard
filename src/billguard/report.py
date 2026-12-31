"""Professional, self-contained HTML report with inline SVG charts (no external files, prints cleanly)."""
import html
import pandas as pd

DISCLAIMER = ("Flags are leads for human review, not proof of fraud or wrongdoing. "
              "Confirm every flag against source records before taking action.")

NAVY, BLUE, GREY = "#14213d", "#2a5db0", "#8a94a6"
PRI = {"High": "#c0392b", "Medium": "#e08e0b", "Low": "#3b8f5a"}
RULE_LABEL = {
    "BILLED_OVER_CLOCKED": "Billed more than clocked", "BILLED_OVER_AUTHORIZED": "Billed over authorization",
    "OVERLAPPING_VISITS": "Overlapping visits", "IMPOSSIBLE_TRAVEL": "Impossible travel time",
    "EXCESSIVE_DAILY_HOURS": "Excessive daily hours", "HIGH_MANUAL_EDITS": "High manual entries",
    "DUPLICATE_VISIT": "Duplicate visit", "IDENTICAL_TIMES": "Identical clock times",
    "GPS_MISMATCH": "GPS mismatch", "ANOMALY_ONLY": "Statistically unusual",
}
esc = html.escape


def _hbar(items, width=520, color=BLUE, fmt=lambda v: f"{v:,.0f}"):
    """Horizontal bar chart as inline SVG. items = [(label, value)]"""
    if not items:
        return "<p class='muted'>No data.</p>"
    mx = max(v for _, v in items) or 1
    row, lab = 26, 190
    h = row * len(items) + 6
    out = [f"<svg viewBox='0 0 {width} {h}' width='100%' role='img'>"]
    for i, (k, v) in enumerate(items):
        y = i * row + 4
        bw = (width - lab - 70) * v / mx
        out.append(f"<text x='{lab-8}' y='{y+15}' text-anchor='end' font-size='12' fill='#333'>{esc(str(k))[:30]}</text>"
                   f"<rect x='{lab}' y='{y+3}' width='{max(bw,1):.1f}' height='16' rx='3' fill='{color}'/>"
                   f"<text x='{lab+bw+6:.1f}' y='{y+15}' font-size='12' fill='#333'>{fmt(v)}</text>")
    out.append("</svg>")
    return "".join(out)


def _donut(parts, size=170):
    """parts = [(label, value, color)]"""
    import math
    tot = sum(v for _, v, _ in parts) or 1
    r, cx, cy, sw = 62, size / 2, size / 2, 26
    circ = 2 * math.pi * r
    off, segs = 0, []
    for _, v, c in parts:
        ln = circ * v / tot
        segs.append(f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='{c}' stroke-width='{sw}' "
                    f"stroke-dasharray='{ln:.2f} {circ-ln:.2f}' stroke-dashoffset='{-off:.2f}' transform='rotate(-90 {cx} {cy})'/>")
        off += ln
    legend = "".join(f"<div class='lg'><i style='background:{c}'></i>{esc(l)} <b>{v:,}</b></div>" for l, v, c in parts)
    svg = (f"<svg viewBox='0 0 {size} {size}' width='{size}' height='{size}'>{''.join(segs)}"
           f"<text x='{cx}' y='{cy-2}' text-anchor='middle' font-size='24' font-weight='700' fill='{NAVY}'>{int(tot):,}</text>"
           f"<text x='{cx}' y='{cy+16}' text-anchor='middle' font-size='11' fill='{GREY}'>flagged</text></svg>")
    return f"<div class='donut'>{svg}<div>{legend}</div></div>"


def _columns(items, width=520, height=170, color=BLUE):
    """Vertical bars. items = [(label, value)]"""
    if not items:
        return "<p class='muted'>No data.</p>"
    mx = max(v for _, v in items) or 1
    n = len(items)
    pad_l, pad_b = 8, 28
    bw = (width - pad_l) / n
    out = [f"<svg viewBox='0 0 {width} {height}' width='100%' role='img'>"]
    ch = height - pad_b - 14
    for i, (k, v) in enumerate(items):
        bh = ch * v / mx
        x = pad_l + i * bw
        out.append(f"<rect x='{x+2:.1f}' y='{14+ch-bh:.1f}' width='{max(bw-4,1):.1f}' height='{bh:.1f}' rx='2' fill='{color}'/>")
        if n <= 16 or i % max(n // 12, 1) == 0:
            out.append(f"<text x='{x+bw/2:.1f}' y='{height-10}' text-anchor='middle' font-size='10' fill='{GREY}'>{esc(str(k))}</text>")
        if v == mx:
            out.append(f"<text x='{x+bw/2:.1f}' y='10' text-anchor='middle' font-size='10' fill='#333'>{int(v)}</text>")
    out.append("</svg>")
    return "".join(out)


def build_findings(flags, summary):
    """Plain-language key findings, generated only from the numbers in the data."""
    if not len(flags):
        return ["No visits were flagged under the current rules."]
    pts = []
    hi = int((flags.priority == "High").sum())
    pts.append(f"{summary['records_flagged']:,} of {summary['records_screened']:,} visits ({summary['pct_flagged']}%) were flagged; "
               f"{hi:,} are High priority and should be reviewed first.")
    cg = flags.groupby("caregiver_id").agg(n=("visit_id", "size"), d=("dollars_at_risk", "sum")).sort_values("d", ascending=False)
    top3 = cg.head(3)
    share = 100 * top3.d.sum() / max(flags.dollars_at_risk.sum(), 1)
    if summary.get('dollars_estimated', True) and flags.dollars_at_risk.sum() > 0:
        pts.append(f"Three caregiver codes ({', '.join(top3.index)}) account for {share:.0f}% of the estimated dollars at risk, "
                   f"which suggests a targeted review is more efficient than a broad one.")
    rc = flags.rules.str.split(", ").explode().value_counts()
    pts.append(f"The most frequent issue is \u201c{RULE_LABEL.get(rc.index[0], rc.index[0])}\u201d ({int(rc.iloc[0]):,} visits).")
    man = flags[flags.clock_method == "MANUAL"]
    if len(man):
        pts.append(f"{100*len(man)/len(flags):.0f}% of flagged visits used manual time entry instead of EVV or IVR.")
    return pts


CSS = f"""
*{{box-sizing:border-box}} body{{font-family:'Segoe UI',Arial,sans-serif;margin:0;background:#f4f6fa;color:#1d2433}}
.wrap{{max-width:1040px;margin:0 auto;padding:0 24px 40px}}
header{{background:{NAVY};color:#fff;padding:28px 0 22px}} header .wrap{{padding-bottom:0}}
header h1{{margin:0;font-size:26px;letter-spacing:.2px}} header p{{margin:6px 0 0;color:#c9d3ea;font-size:13px}}
.badge{{display:inline-block;background:#e08e0b;color:#fff;font-size:11px;font-weight:700;padding:3px 9px;border-radius:10px;margin-left:10px;vertical-align:middle}}
.note{{background:#fff8e6;border-left:4px solid #e08e0b;padding:10px 14px;border-radius:4px;font-size:13px;margin:18px 0}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:18px 0}}
.k{{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(20,33,61,.08);border-top:3px solid {BLUE}}}
.k b{{display:block;font-size:28px;color:{NAVY}}} .k span{{font-size:12px;color:{GREY};text-transform:uppercase;letter-spacing:.6px}}
.k.red{{border-top-color:#c0392b}} .k.red b{{color:#c0392b}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.card{{background:#fff;border-radius:10px;padding:18px 20px;box-shadow:0 1px 3px rgba(20,33,61,.08);margin-bottom:14px}}
.card h2{{font-size:14px;margin:0 0 12px;color:{NAVY};text-transform:uppercase;letter-spacing:.6px}}
.card ul{{margin:0;padding-left:18px;font-size:14px;line-height:1.6}}
.donut{{display:flex;align-items:center;gap:22px}} .lg{{font-size:13px;margin:6px 0}} .lg i{{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:8px}}
table{{border-collapse:collapse;width:100%;font-size:12px}} th{{background:{NAVY};color:#fff;text-align:left;padding:8px;font-weight:600}}
td{{padding:8px;border-bottom:1px solid #e6e9f0;vertical-align:top}} tr:nth-child(even) td{{background:#fafbfd}}
.p{{display:inline-block;color:#fff;font-weight:700;font-size:11px;padding:2px 8px;border-radius:9px}}
.muted{{color:{GREY};font-size:13px}} .meth{{font-size:13px;line-height:1.6;color:#39435a}}
footer{{font-size:11px;color:{GREY};text-align:center;margin-top:20px}}
@media print{{body{{background:#fff}} .card,.k{{box-shadow:none;border:1px solid #dde1ea}} header{{-webkit-print-color-adjust:exact;print-color-adjust:exact}} .k,.card{{break-inside:avoid}}}}
@media(max-width:720px){{.kpis{{grid-template-columns:1fr 1fr}} .grid{{grid-template-columns:1fr}}}}
"""


def build_html_report(flags: pd.DataFrame, summary: dict, title="BillGuard Pro Screening Report", synthetic=False) -> str:
    n = len(flags)
    pri = flags.priority.value_counts() if n else pd.Series(dtype=int)
    donut = _donut([(p, int(pri.get(p, 0)), PRI[p]) for p in ["High", "Medium", "Low"]])
    rc = flags.rules.str.split(", ").explode().value_counts() if n else pd.Series(dtype=int)
    rules_chart = _hbar([(RULE_LABEL.get(k, k), int(v)) for k, v in rc.items()])
    est = summary.get("dollars_estimated", True)
    if est:
        cg = (flags.groupby("caregiver_id").dollars_at_risk.sum().sort_values(ascending=False)) if n else pd.Series(dtype=float)
        cg = cg[cg > 0].head(8)
        cg_title = "Top caregiver codes by dollars at risk"
        cg_chart = _hbar([(k, float(v)) for k, v in cg.items()], color="#c0392b", fmt=lambda v: f"${v:,.0f}")
    else:
        cg = flags.caregiver_id.value_counts().head(8) if n else pd.Series(dtype=int)
        cg_title = "Top caregiver codes by flagged visits"
        cg_chart = _hbar([(k, int(v)) for k, v in cg.items()], color="#c0392b")
    skipped = summary.get("skipped_checks", [])
    skip_note = ""
    if skipped or not est:
        parts = []
        if skipped:
            parts.append("Checks not run because the data had no matching column: " + ", ".join(RULE_LABEL.get(x, x) for x in skipped) + ".")
        if not est:
            parts.append("Dollar estimates are not shown because no billing rate was provided.")
        skip_note = "<div class='note' style='border-left-color:#8a94a6;background:#f1f3f7'>" + esc(" ".join(parts)) + "</div>"
    dollars_kpi = (f"<div class='k red'><b>${summary['dollars_at_risk']:,.0f}</b><span>Estimated dollars at risk</span></div>" if est
                   else "<div class='k'><b>n/a</b><span>Dollars at risk (no rate given)</span></div>")
    days = pd.to_datetime(flags.clock_in).dt.strftime("%m-%d").value_counts().sort_index() if n else pd.Series(dtype=int)
    day_chart = _columns([(k, int(v)) for k, v in days.items()], width=1000, height=190)
    bins = [0, 40, 50, 60, 70, 80, 90, 101]
    labs = ["<40", "40s", "50s", "60s", "70s", "80s", "90+"]
    hist = pd.cut(flags.risk_score, bins=bins, labels=labs, right=False).value_counts().reindex(labs).fillna(0) if n else pd.Series(dtype=int)
    hist_chart = _columns([(k, int(v)) for k, v in hist.items()], color=NAVY)

    finds = "".join(f"<li>{esc(t)}</li>" for t in build_findings(flags, summary))
    kpis = (f"<div class='kpis'>"
            f"<div class='k'><b>{summary['records_screened']:,}</b><span>Visits screened</span></div>"
            f"<div class='k'><b>{summary['records_flagged']:,}</b><span>Flagged ({summary['pct_flagged']}%)</span></div>"
            f"<div class='k'><b>{summary['caregivers_flagged']}</b><span>Caregivers with flags</span></div>"
            f"{dollars_kpi}</div>")

    rows = "".join(
        f"<tr><td>{esc(str(r.visit_id))}</td><td>{esc(str(r.caregiver_id))}</td><td><b>{r.risk_score}</b></td>"
        f"<td><span class='p' style='background:{PRI.get(r.priority,GREY)}'>{esc(r.priority)}</span></td>"
        f"<td>{('$' + format(r.dollars_at_risk, ',.0f')) if est else 'n/a'}</td><td>{esc(r.reasons)}</td><td>{esc(r.recommended_actions.split(' | ')[0])}</td></tr>"
        for r in flags.head(25).itertuples())
    note = "<div class='note'><b>Synthetic demonstration data.</b> Every number below comes from fake data with planted patterns. It is not real-world accuracy.</div>" if synthetic else ""
    badge = "<span class='badge'>SAMPLE DATA</span>" if synthetic else ""
    return f"""<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>{esc(title)}</title><style>{CSS}</style></head><body>
<header><div class='wrap'><h1>{esc(title)}{badge}</h1><p>Billing integrity screening report &middot; {summary['records_screened']:,} visits reviewed</p></div></header>
<div class='wrap'>{note}<div class='note' style='border-left-color:{BLUE};background:#eef3fc'>{esc(DISCLAIMER)}</div>
{skip_note}{kpis}
<div class='card'><h2>Key findings</h2><ul>{finds}</ul></div>
<div class='grid'>
<div class='card'><h2>Review priority</h2>{donut}</div>
<div class='card'><h2>Risk score distribution</h2>{hist_chart}</div>
<div class='card'><h2>Issues found (visits per rule)</h2>{rules_chart}</div>
<div class='card'><h2>{cg_title}</h2>{cg_chart}</div>
</div>
<div class='card'><h2>Flagged visits by day</h2>{day_chart}</div>
<div class='card'><h2>Top 25 visits to review first</h2>
<table><tr><th>Visit</th><th>Caregiver</th><th>Risk</th><th>Priority</th><th>$ at risk</th><th>Why flagged</th><th>Suggested first step</th></tr>{rows}</table>
<p class='muted'>The full ranked list is in the downloaded CSV.</p></div>
<div class='card'><h2>How to read this report</h2><div class='meth'>
Each visit is checked against nine billing rules (for example billed hours above clocked hours, overlapping visits, impossible travel)
and scored by an unsupervised anomaly model that needs no labeled fraud data. The risk score (0 to 100) combines both.
High is 70 or above, Medium is 40 to 69. Dollars at risk is the largest dollar difference tied to a visit, counted once per visit.
Caregiver and patient codes are your own pseudonymous IDs. Open-source method: github.com/asif-hasan92/billguard</div></div>
<footer>Generated by BillGuard Pro (open source, MIT license). Flags are leads for review, not findings of fraud.</footer>
</div></body></html>"""
