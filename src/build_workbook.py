"""Build the transformation workbook from the SQL outputs.

python src/build_workbook.py

Colour code, so a reviewer can see what is derived and what is assumed:
    blue text   - a figure measured from the log
    black text  - a live formula
    yellow fill - an assumption you are meant to change
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "model" / "process_transformation.xlsx"

F = "Arial"
BLUE = Font(name=F, size=10, color="0000FF")
BLACK = Font(name=F, size=10)
BOLD = Font(name=F, size=10, bold=True)
TITLE = Font(name=F, size=14, bold=True)
H2 = Font(name=F, size=11, bold=True)
MUTED = Font(name=F, size=9, italic=True, color="595959")
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="D9D9D9")
BOX = Border(bottom=Side(style="thin", color="BFBFBF"))

PCT = "0.0%"
NUM = "#,##0"
DAYS = "#,##0.0"


def load(n):
    return pd.read_csv(RESULTS / f"{n}.csv")


def put(ws, r, c, v, font=BLACK, fmt=None, fill=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    return cell


def header(ws, r, labels, start=2):
    for i, lab in enumerate(labels):
        c = put(ws, r, start + i, lab, BOLD, fill=HEAD)
        c.border = BOX
        c.alignment = Alignment(horizontal="center", wrap_text=True)


def widths(ws, spec):
    for col, w in spec.items():
        ws.column_dimensions[get_column_letter(col)].width = w


def dump(ws, r, frame, cols, fmts=None, start=2):
    """Write a dataframe as blue measured values; returns the next free row."""
    fmts = fmts or {}
    header(ws, r, list(cols.values()), start)
    r += 1
    for _, row in frame.iterrows():
        for i, key in enumerate(cols):
            v = row[key]
            if isinstance(v, str):
                put(ws, r, start + i, v, BLUE)
            else:
                put(ws, r, start + i, float(v), BLUE, fmts.get(key, DAYS))
        r += 1
    return r


def main() -> int:
    quality = load("00_data_quality")
    overview = load("01_process_overview")
    variants = load("02_variants")
    rework = load("03_rework")
    handoffs = load("04_handoffs")
    bottle = load("05_bottlenecks")
    sla = load("06_sla")
    steps = load("07_steps_vs_outcome")
    autos = load("08_automation_candidates")
    decomp = load("09_cycle_time_decomposition")

    ov = overview.iloc[0]
    allc = decomp[decomp["scope"] == "all channels"].iloc[0]

    wb = Workbook()
    wb.remove(wb.active)

    # ---------------- Cover ----------------
    ws = wb.create_sheet("Cover")
    widths(ws, {1: 3, 2: 46, 3: 13, 4: 13, 5: 13, 6: 34})
    put(ws, 2, 2, "Front-to-Back Process Transformation", TITLE)
    put(ws, 3, 2, "Real case-handling workflow, 1,434 cases, 8,577 events", MUTED)

    put(ws, 5, 2, "Question", H2)
    put(ws, 6, 2, "Where does the time go, and what should a transformation "
                  "programme fix first?", BLACK)

    put(ws, 8, 2, "Answer", H2)
    put(ws, 9, 2, "Not the handoffs. Only about a tenth of elapsed time happens", BLACK)
    put(ws, 10, 2, "between the logged steps; the rest is before the first one", BLACK)
    put(ws, 11, 2, "and after the last. Instrument those two windows first.", BLACK)

    put(ws, 13, 2, "Mean cycle time (days)", BLACK)
    put(ws, 13, 3, "=Decomposition!D6", BLACK, DAYS)
    put(ws, 14, 2, "   of which: intake, before the first logged step", BLACK)
    put(ws, 14, 3, "=Decomposition!E6", BLACK, DAYS)
    put(ws, 14, 4, "=C14/$C$13", BLACK, PCT)
    put(ws, 15, 2, "   of which: inside the logged workflow", BLACK)
    put(ws, 15, 3, "=Decomposition!F6", BLACK, DAYS)
    put(ws, 15, 4, "=C15/$C$13", BOLD, PCT)
    put(ws, 16, 2, "   of which: closure, after the last logged step", BLACK)
    put(ws, 16, 3, "=Decomposition!G6", BLACK, DAYS)
    put(ws, 16, 4, "=C16/$C$13", BLACK, PCT)
    put(ws, 17, 2, "Check: the three windows must sum to the cycle", MUTED)
    put(ws, 17, 3, "=C14+C15+C16", MUTED, DAYS)

    put(ws, 19, 2, "SLA breach rate against the committed date", BLACK)
    put(ws, 19, 3, "=SUM(SLA!F6:F10)/SUM(SLA!C6:C10)", BOLD, PCT)
    put(ws, 20, 2, "Handoffs per case", BLACK)
    put(ws, 20, 3, 3.79, BLUE, "0.00")
    put(ws, 21, 2, "Share of cases on the single most common path", BLACK)
    put(ws, 21, 3, "=Variants!D6/100", BLACK, PCT)

    put(ws, 23, 2, "Colour code", H2)
    put(ws, 24, 2, "Blue text", BLUE)
    put(ws, 24, 3, "measured from the log", MUTED)
    put(ws, 25, 2, "Black text", BLACK)
    put(ws, 25, 3, "live formula", MUTED)
    put(ws, 26, 2, "Yellow fill", BLACK, fill=YELLOW)
    put(ws, 26, 3, "assumption to change", MUTED)

    put(ws, 28, 2, "Scope", H2)
    put(ws, 29, 2, "A real public-sector case-handling process, not a bank. The "
                   "domain differs; the analysis -- handoffs, rework, queue time, "
                   "SLA breach, automation screening -- is the same work.", MUTED)

    # ---------------- Decomposition ----------------
    ws = wb.create_sheet("Decomposition")
    widths(ws, {1: 3, 2: 15, 3: 9, 4: 12, 5: 12, 6: 12, 7: 12, 8: 11, 9: 11, 10: 11})
    put(ws, 2, 2, "Where the cycle time goes", TITLE)
    put(ws, 3, 2, "Intake = start to first logged event. Worked = across logged "
                  "events. Closure = last logged event to recorded end.", MUTED)
    dump(ws, 5, decomp,
         {"scope": "Scope", "cases": "Cases", "mean_cycle_days": "Cycle days",
          "mean_intake_days": "Intake", "mean_worked_days": "Worked",
          "mean_closure_days": "Closure", "pct_intake": "% intake",
          "pct_worked": "% worked", "pct_closure": "% closure"},
         {"cases": NUM})
    put(ws, 13, 2, "The pattern holds in every channel: the logged workflow is "
                   "the smallest of the three windows everywhere.", MUTED)

    # ---------------- Benefit case ----------------
    ws = wb.create_sheet("Benefit case")
    widths(ws, {1: 3, 2: 40, 3: 13, 4: 13, 5: 13, 6: 13, 7: 13, 8: 30})
    put(ws, 2, 2, "What is actually available to a programme", TITLE)
    put(ws, 3, 2, "Benefits are stated in days of cycle time. The log carries no "
                  "cost or headcount data, so converting to money here would be "
                  "invention.", MUTED)

    put(ws, 5, 2, "Measured today", H2)
    put(ws, 6, 2, "Mean cycle time (days)", BLACK)
    put(ws, 6, 3, "=Decomposition!D6", BLACK, DAYS)
    put(ws, 7, 2, "Intake window (days)", BLACK)
    put(ws, 7, 3, "=Decomposition!E6", BLACK, DAYS)
    put(ws, 8, 2, "Worked window (days)", BLACK)
    put(ws, 8, 3, "=Decomposition!F6", BLACK, DAYS)
    put(ws, 9, 2, "Closure window (days)", BLACK)
    put(ws, 9, 3, "=Decomposition!G6", BLACK, DAYS)

    put(ws, 11, 2, "Assumed improvement", H2)
    put(ws, 12, 2, "Intake window reduced by", BLUE, fill=YELLOW)
    put(ws, 12, 3, 0.30, BLUE, PCT, fill=YELLOW)
    put(ws, 13, 2, "Worked window reduced by", BLUE, fill=YELLOW)
    put(ws, 13, 3, 0.30, BLUE, PCT, fill=YELLOW)
    put(ws, 14, 2, "Closure window reduced by", BLUE, fill=YELLOW)
    put(ws, 14, 3, 0.30, BLUE, PCT, fill=YELLOW)

    put(ws, 16, 2, "Days saved per case", H2)
    put(ws, 17, 2, "from intake", BLACK)
    put(ws, 17, 3, "=C7*C12", BLACK, DAYS)
    put(ws, 18, 2, "from the logged workflow", BLACK)
    put(ws, 18, 3, "=C8*C13", BLACK, DAYS)
    put(ws, 19, 2, "from closure", BLACK)
    put(ws, 19, 3, "=C9*C14", BLACK, DAYS)
    put(ws, 20, 2, "Total", BOLD)
    put(ws, 20, 3, "=SUM(C17:C19)", BOLD, DAYS)
    put(ws, 21, 2, "New mean cycle time", BOLD)
    put(ws, 21, 3, "=C6-C20", BOLD, DAYS)

    put(ws, 23, 2, "The ceiling on process-step work", H2)
    put(ws, 24, 2, "Days saved if ALL time inside the logged workflow vanished", BLACK)
    put(ws, 24, 3, "=C8", BOLD, DAYS)
    put(ws, 25, 2, "as a share of cycle time", BLACK)
    put(ws, 25, 3, "=C8/C6", BOLD, PCT)
    put(ws, 26, 2, "A perfect process-step programme -- zero queue, zero rework, "
                   "zero handoff delay -- buys only this.", MUTED)

    put(ws, 28, 2, "Cycle time across intake and closure improvement (days)", H2)
    put(ws, 29, 2, "closure reduction down the side, intake across the top", MUTED)
    for i, v in enumerate([0.0, 0.1, 0.2, 0.3, 0.4]):
        put(ws, 30, 4 + i, v, BLUE, PCT, fill=YELLOW)
    for j, v in enumerate([0.0, 0.1, 0.2, 0.3, 0.4]):
        row = 31 + j
        put(ws, row, 3, v, BLUE, PCT, fill=YELLOW)
        for i in range(5):
            col = get_column_letter(4 + i)
            put(ws, row, 4 + i,
                f"=$C$6-$C$7*{col}$30-$C$9*$C{row}", BLACK, DAYS)

    # ---------------- the measured sheets ----------------
    ws = wb.create_sheet("Overview")
    widths(ws, {1: 3, 2: 34, 3: 16})
    put(ws, 2, 2, "Process at a glance", TITLE)
    r = 4
    for label, key, fmt in [
        ("Cases", "cases", NUM), ("Events", "events", NUM),
        ("Distinct activities", "activities", NUM),
        ("Work groups", "work_groups", NUM), ("People", "people", NUM),
        ("Mean steps per case", "avg_steps_per_case", "0.00"),
        ("Most steps in one case", "max_steps_in_one_case", NUM),
        ("Closed cases used for timing", "closed_cases", NUM),
        ("Mean cycle (days)", "mean_cycle_days", DAYS),
        ("Median cycle (days)", "median_cycle_days", DAYS),
        ("P90 cycle (days)", "p90_cycle_days", DAYS),
        ("Longest cycle (days)", "max_cycle_days", DAYS),
    ]:
        put(ws, r, 2, label, BLACK)
        put(ws, r, 3, float(ov[key]), BLUE, fmt)
        r += 1
    put(ws, r + 1, 2, "Median well below mean: a tail of long cases, not a "
                      "uniformly slow process.", MUTED)

    ws = wb.create_sheet("Variants")
    widths(ws, {1: 3, 2: 7, 3: 9, 4: 11, 5: 13, 6: 92})
    put(ws, 2, 2, "Path variants", TITLE)
    put(ws, 3, 2, "How much of the volume runs on how few routes.", MUTED)
    dump(ws, 5, variants,
         {"rank": "Rank", "cases": "Cases", "pct_of_cases": "% of cases",
          "cumulative_pct": "Cumulative %", "variant": "Path"},
         {"rank": NUM, "cases": NUM})

    ws = wb.create_sheet("Rework")
    widths(ws, {1: 3, 2: 46, 3: 11, 4: 12, 5: 12, 6: 12, 7: 12, 8: 11, 9: 20})
    put(ws, 2, 2, "Rework: work done more than once", TITLE)
    dump(ws, 4, rework,
         {"activity": "Activity", "cases_touching": "Cases",
          "total_executions": "Executions", "cases_with_repeat": "With repeat",
          "pct_cases_repeating": "% repeating", "wasted_executions": "Wasted",
          "worst_case_repeats": "Worst case", "note": "Note"},
         {"cases_touching": NUM, "total_executions": NUM,
          "cases_with_repeat": NUM, "wasted_executions": NUM,
          "worst_case_repeats": NUM, "pct_cases_repeating": "0.00"})

    ws = wb.create_sheet("Handoffs")
    widths(ws, {1: 3, 2: 13, 3: 13, 4: 11, 5: 14, 6: 15, 7: 15})
    put(ws, 2, 2, "Handoffs between work groups", TITLE)
    put(ws, 3, 2, "Every row is a point where a case changes hands.", MUTED)
    r = dump(ws, 5, handoffs,
             {"from_group": "From", "to_group": "To", "handoffs": "Handoffs",
              "pct_of_all_handoffs": "% of all", "mean_wait_hours": "Mean wait (h)",
              "max_wait_hours": "Max wait (h)"},
             {"handoffs": NUM, "pct_of_all_handoffs": "0.00"})
    put(ws, r + 1, 2, "'EMPTY' is the log's own value where no group was "
                      "recorded, kept rather than dropped.", MUTED)

    ws = wb.create_sheet("Bottlenecks")
    widths(ws, {1: 3, 2: 42, 3: 42, 4: 12, 5: 14, 6: 13, 7: 16})
    put(ws, 2, 2, "Where cases wait", TITLE)
    put(ws, 3, 2, "Ranked by total days the whole log spends on each transition.", MUTED)
    dump(ws, 5, bottle,
         {"from_activity": "From", "to_activity": "To",
          "transitions": "Transitions", "mean_wait_days": "Mean wait (d)",
          "max_wait_days": "Max (d)", "total_days_waiting": "Total days"},
         {"transitions": NUM, "total_days_waiting": NUM})

    ws = wb.create_sheet("SLA")
    widths(ws, {1: 3, 2: 12, 3: 9, 4: 14, 5: 15, 6: 11, 7: 13, 8: 18, 9: 12})
    put(ws, 2, 2, "On-time delivery by channel", TITLE)
    put(ws, 3, 2, "Against the date committed when the case opened.", MUTED)
    r = dump(ws, 5, sla.fillna(0),
             {"channel": "Channel", "cases": "Cases",
              "mean_cycle_days": "Mean cycle", "mean_committed_days": "Committed",
              "breached": "Breached", "breach_rate_pct": "Breach %",
              "mean_days_late_when_breached": "Mean days late", "mean_steps": "Steps"},
             {"cases": NUM, "breached": NUM, "breach_rate_pct": "0.00",
              "mean_steps": "0.00"})
    put(ws, r, 2, "All", BOLD)
    put(ws, r, 3, f"=SUM(C6:C{r-1})", BOLD, NUM)
    put(ws, r, 6, f"=SUM(F6:F{r-1})", BOLD, NUM)
    put(ws, r, 7, f"=100*G{r}", BOLD, "0.00") if False else None
    put(ws, r, 7, f"=100*F{r}/C{r}", BOLD, "0.00")

    r += 2
    put(ws, r, 2, "Breach rate by number of steps", H2)
    dump(ws, r + 1, steps,
         {"step_band": "Steps", "cases": "Cases", "pct_of_cases": "% of cases",
          "mean_cycle_days": "Mean cycle", "breach_rate_pct": "Breach %"},
         {"cases": NUM, "pct_of_cases": "0.00", "breach_rate_pct": "0.00"})

    ws = wb.create_sheet("Automation")
    widths(ws, {1: 3, 2: 44, 3: 12, 4: 11, 5: 11, 6: 17, 7: 15, 8: 15})
    put(ws, 2, 2, "Automation screening", TITLE)
    put(ws, 3, 2, "Frequent, consistent and quick steps score highest. A ranking, "
                  "not a decision.", MUTED)
    dump(ws, 5, autos,
         {"activity": "Activity", "executions": "Executions",
          "people_doing_it": "People", "groups_doing_it": "Groups",
          "mean_hours_since_prev": "Mean hours", "coefficient_of_variation": "CoV",
          "automation_score": "Score"},
         {"executions": NUM, "people_doing_it": NUM, "groups_doing_it": NUM,
          "mean_hours_since_prev": "0.00", "coefficient_of_variation": "0.00",
          "automation_score": NUM})

    ws = wb.create_sheet("Data quality")
    widths(ws, {1: 3, 2: 40, 3: 14, 4: 50})
    put(ws, 2, 2, "What was excluded, and why", TITLE)
    q = quality.iloc[0]
    rows = [
        ("Cases in the log", "cases", "all of them"),
        ("Still open at extract", "still_open",
         "no end date, so no cycle time; excluded from all timing"),
        ("End date before start date", "ends_before_start",
         "impossible; excluded rather than clamped to zero"),
        ("Committed date differs from deadline", "planned_differs_from_deadline",
         "two date fields disagree; SLA uses the committed date"),
        ("Cases usable for cycle time", "usable_for_cycle_time",
         "the denominator behind every timing figure"),
    ]
    r = 4
    header(ws, r, ["Check", "Cases", "Treatment"])
    r += 1
    for label, key, note in rows:
        put(ws, r, 2, label, BLACK)
        put(ws, r, 3, int(q[key]), BLUE, NUM)
        put(ws, r, 4, note, MUTED)
        r += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
