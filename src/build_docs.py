"""Rebuild docs/index.html from results/.  python src/build_docs.py"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "docs" / "index.html"


def load(n):
    return pd.read_csv(RESULTS / f"{n}.csv")


def table(df, cols, pct=(), hi=None, muted=None):
    head = "".join(f"<th>{v}</th>" for v in cols.values())
    body = []
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if c in pct:
                cells.append(f"<td class='n'>{float(v):.1f}%</td>")
            elif isinstance(v, str):
                cells.append(f"<td>{v}</td>")
            elif float(v).is_integer():
                cells.append(f"<td class='n'>{int(v):,}</td>")
            else:
                cells.append(f"<td class='n'>{v:,.1f}</td>")
        cls = " class='hi'" if hi and hi(r) else (" class='muted'" if muted and muted(r) else "")
        body.append(f"<tr{cls}>{''.join(cells)}</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def main() -> int:
    quality = load("00_data_quality").iloc[0]
    ov = load("01_process_overview").iloc[0]
    variants = load("02_variants")
    rework = load("03_rework").head(8)
    handoffs = load("04_handoffs").head(8)
    bottle = load("05_bottlenecks").head(8)
    sla = load("06_sla")
    steps = load("07_steps_vs_outcome")
    autos = load("08_automation_candidates")
    decomp = load("09_cycle_time_decomposition")
    allc = decomp.iloc[0]

    total_wait = bottle["total_days_waiting"].sum()
    top = bottle.iloc[0]

    # The three-window bar, drawn as one stacked rule.
    seg = [("Intake", allc["pct_intake"], "a"), ("Worked", allc["pct_worked"], "b"),
           ("Closure", allc["pct_closure"], "c")]
    stack = "".join(f"<span class='seg seg-{k}' style='width:{v}%' "
                    f"title='{n} {v}%'></span>" for n, v, k in seg)
    legend = " ".join(f"<span class='key'><i class='seg-{k}'></i>{n} "
                      f"<strong>{v:.0f}%</strong></span>" for n, v, k in seg)

    html = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Process Transformation Review</title>
<style>
:root {{
  --bg:#fbfaf8;--panel:#fff;--ink:#1a1a1a;--muted:#6b6b6b;--line:#e6e3de;
  --accent:#1f6f54;--warn:#b4531f;--rule:#d8d4cd;--cool:#3d6b94;
}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{
  --bg:#15161a;--panel:#1d1f24;--ink:#eceae6;--muted:#9c9a95;--line:#2d3038;
  --accent:#53b78f;--warn:#e08a4e;--rule:#343842;--cool:#6fa3cf;}}}}
:root[data-theme="dark"]{{--bg:#15161a;--panel:#1d1f24;--ink:#eceae6;--muted:#9c9a95;
  --line:#2d3038;--accent:#53b78f;--warn:#e08a4e;--rule:#343842;--cool:#6fa3cf;}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);
  font:16px/1.6 ui-sans-serif,-apple-system,"Segoe UI",Inter,system-ui,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:48px 16px 80px}}
h1{{font-size:clamp(1.6rem,4vw,2.3rem);line-height:1.2;margin:0 0 8px;letter-spacing:-.02em}}
h2{{font-size:1.15rem;margin:44px 0 6px;letter-spacing:-.01em}}
.sub{{color:var(--muted);margin:0 0 6px}}
.lede{{color:var(--muted);max-width:64ch;margin:0 0 26px}}
.panel{{background:var(--panel);border:1px solid var(--line);border-radius:12px;
  padding:18px 20px;margin:14px 0;overflow-x:auto}}
.flag{{border-left:3px solid var(--warn)}}
.kpis{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin:24px 0}}
.kpi{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.kpi .n{{font-size:1.5rem;font-weight:650;letter-spacing:-.02em;font-variant-numeric:tabular-nums}}
.kpi .l{{color:var(--muted);font-size:.82rem;margin-top:2px}}
table{{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap}}
td.n{{text-align:right}}
th{{color:var(--muted);font-weight:600;font-size:.78rem;text-transform:uppercase;letter-spacing:.04em}}
tbody tr:last-child td{{border-bottom:none}}
tr.hi td{{color:var(--warn);font-weight:600}}
tr.muted td{{color:var(--muted)}}
.note{{font-size:.86rem;color:var(--muted);max-width:66ch}}
.stack{{display:flex;height:34px;border-radius:8px;overflow:hidden;border:1px solid var(--line)}}
.seg{{display:block;height:100%}}
.seg-a{{background:var(--cool)}} .seg-b{{background:var(--warn)}} .seg-c{{background:var(--rule)}}
.legend{{margin-top:10px;font-size:.86rem;color:var(--muted);display:flex;gap:18px;flex-wrap:wrap}}
.key i{{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;
  vertical-align:-1px}}
a{{color:var(--accent)}}
</style></head><body><div class="wrap">

<h1>Front-to-Back Process Review</h1>
<p class="sub">{int(ov['cases']):,} cases · {int(ov['events']):,} events · {int(ov['activities'])} activities · {int(ov['work_groups'])} work groups</p>
<p class="lede">A process-mining review of a real case-handling workflow — variants,
rework, handoffs, queue time, service levels and automation screening. The
headline is that almost none of it matters as much as it looks like it does.</p>

<div class="kpis">
  <div class="kpi"><div class="n">{ov['mean_cycle_days']:.1f}d</div><div class="l">mean cycle time</div></div>
  <div class="kpi"><div class="n">{allc['pct_worked']:.0f}%</div><div class="l">of it inside the logged workflow</div></div>
  <div class="kpi"><div class="n">29.3%</div><div class="l">of cases miss the committed date</div></div>
  <div class="kpi"><div class="n">3.79</div><div class="l">handoffs per case</div></div>
  <div class="kpi"><div class="n">{variants['pct_of_cases'].iloc[0]:.0f}%</div><div class="l">on the single commonest path</div></div>
</div>

<h2>Where the 59 days actually go</h2>
<div class="panel flag">
  <div class="stack">{stack}</div>
  <div class="legend">{legend}</div>
</div>
<p class="note">Everything a conventional process review produces — variant maps,
handoff diagrams, queue times, rework counts — describes the middle band. Remove
<em>every</em> queue, handoff delay and rework loop in the logged workflow and mean
cycle time falls from <strong>{ov['mean_cycle_days']:.1f} to {ov['mean_cycle_days'] - allc['mean_worked_days']:.1f} days</strong>.
The other {100 - allc['pct_worked']:.0f}% of the clock is not instrumented at all.</p>

<div class="panel">
{table(decomp, {'scope': 'Scope', 'cases': 'Cases', 'mean_cycle_days': 'Cycle (d)',
                'mean_intake_days': 'Intake', 'mean_worked_days': 'Worked',
                'mean_closure_days': 'Closure', 'pct_worked': '% worked'},
       pct=('pct_worked',), hi=lambda r: r['scope'] == 'all channels')}
</div>
<p class="note">The pattern holds in every channel. It is structural, not a quirk of one route.</p>

<h2>How this nearly went wrong</h2>
<p class="note">The bottleneck analysis came out clean: one transition accounts for
<strong>{int(top['total_days_waiting']):,} days of waiting</strong> across {int(top['transitions'])}
occurrences — about <strong>31% of all queue time</strong>. The obvious thing to fix.
Then the arithmetic refused to close: the gaps between logged steps total roughly
5.4 days per case against a 59-day cycle. The bottleneck is real, and it is 31% of a
window worth {allc['pct_worked']:.0f}% of the total — about <strong>1.8 days of the 59</strong>.
A programme that opened with it would have reported a real improvement and moved the
number almost not at all.</p>
<div class="panel">
{table(bottle, {'from_activity': 'From', 'to_activity': 'To', 'transitions': 'Count',
                'mean_wait_days': 'Mean (d)', 'total_days_waiting': 'Total days'},
       hi=lambda r: r['total_days_waiting'] == top['total_days_waiting'])}
</div>

<h2>Service levels</h2>
<div class="panel">
{table(sla.fillna(0), {'channel': 'Channel', 'cases': 'Cases',
                       'mean_cycle_days': 'Mean cycle (d)', 'breach_rate_pct': 'Breach rate',
                       'mean_days_late_when_breached': 'Mean days late'},
       pct=('breach_rate_pct',), hi=lambda r: r['breach_rate_pct'] > 35)}
</div>
<p class="note">The highest-volume channel performs best. e-mail is worst on both counts —
small volume, but when it breaches it breaches by more than two months.</p>

<div class="panel">
{table(steps, {'step_band': 'Steps in case', 'cases': 'Cases',
               'mean_cycle_days': 'Mean cycle (d)', 'breach_rate_pct': 'Breach rate'},
       pct=('breach_rate_pct',), hi=lambda r: r['breach_rate_pct'] > 50)}
</div>
<p class="note">Cases with 7–9 steps breach at <strong>56.3%</strong> against 15.1% for 1–4.
Usable, because step count is visible on day three while cycle time is only knowable at the
end. Not monotone — 10+ step cases breach less than 7–9 — so it is a flag worth testing,
not a scoring model.</p>

<h2>Rework and handoffs</h2>
<div class="panel">
{table(rework, {'activity': 'Activity', 'cases_touching': 'Cases',
                'cases_with_repeat': 'With repeat', 'pct_cases_repeating': '% repeating',
                'worst_case_repeats': 'Worst', 'wasted_executions': 'Wasted'},
       pct=('pct_cases_repeating',), hi=lambda r: 'Adjust' in str(r['activity']))}
</div>
<p class="note">Highlighted rows are the process's own explicit correction steps. One of
them repeats within a case up to five times — a correction that itself needs correcting.</p>

<div class="panel">
{table(handoffs, {'from_group': 'From', 'to_group': 'To', 'handoffs': 'Handoffs',
                  'mean_wait_hours': 'Mean wait (h)', 'max_wait_hours': 'Max wait (h)'},
       hi=lambda r: r['max_wait_hours'] > 5000)}
</div>
<p class="note">The slowest handoff averages 73.7 hours, with a worst case of
<strong>6,455 hours — 269 days</strong> on a single handoff. "EMPTY" is the log's own value
where no group was recorded; kept rather than dropped.</p>

<h2>Automation screening</h2>
<div class="panel">
{table(autos, {'activity': 'Activity', 'executions': 'Executions',
               'people_doing_it': 'People', 'mean_hours_since_prev': 'Mean hours',
               'coefficient_of_variation': 'CoV', 'automation_score': 'Score'})}
</div>
<p class="note">Frequent, consistent and quick steps score highest — a ranking, not a
decision. The top candidate is executed 1,300 times by 33 people, and is also the source of
the biggest queue in the process.</p>

<h2>What was excluded</h2>
<div class="panel">
<table><thead><tr><th>Check</th><th class='n'>Cases</th><th>Treatment</th></tr></thead><tbody>
<tr><td>Still open at extract</td><td class='n'>{int(quality['still_open'])}</td><td>no end date, so no cycle time</td></tr>
<tr><td>End date before start date</td><td class='n'>{int(quality['ends_before_start'])}</td><td>impossible; excluded, not clamped to zero</td></tr>
<tr><td>Committed date differs from deadline</td><td class='n'>{int(quality['planned_differs_from_deadline'])}</td><td>two fields disagree; SLA uses the committed date</td></tr>
<tr><td>Usable for cycle time</td><td class='n'>{int(quality['usable_for_cycle_time']):,}</td><td>the denominator behind every timing figure</td></tr>
</tbody></table>
</div>

<p class="note" style="margin-top:40px">
Real-life event log, publicly released for research. A public-sector case-handling
process, not a banking one — the domain differs, the method does not. No cost or
headcount data, so benefits are stated in days rather than money. ·
<a href="https://github.com/f20220970-debug/process-transformation-lab">SQL, workbook and memo on GitHub</a>
</p>
</div></body></html>"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
