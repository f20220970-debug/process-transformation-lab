# Front-to-Back Process Transformation Review

**Process mining on a real case-handling workflow: path variants, rework, department handoffs, queue time, service levels and automation screening — and the reason almost none of it matters as much as it appears to.**

Built for a Deutsche Bank (DBOI) operations application.

📊 **[Results](https://f20220970-debug.github.io/process-transformation-lab/)** · [Memo](reports/transformation_memo.md) · [Workbook](model/process_transformation.xlsx) · [SQL](sql/)

---

## The finding

Mean cycle time is **59.1 days**. It splits into three windows:

| Window | Days | Share |
| --- | --- | --- |
| **Intake** — case start to the first logged activity | 22.6 | **38%** |
| **Worked** — across every logged activity | 5.5 | **9%** |
| **Closure** — last logged activity to recorded end | 30.9 | **52%** |

Everything a conventional process review produces — variant maps, handoff diagrams, queue times, rework counts — describes the **9%**. Remove *every* queue, handoff delay and rework loop inside the logged workflow and mean cycle time falls from **59.1 days to 53.6**.

The other 91% of the clock is not instrumented at all. The pattern holds in **every channel** (intake 37–44%, worked 9–14%, closure 43–54%), so it is structural rather than a quirk of one route.

## How the analysis nearly went wrong

The bottleneck result came out clean and compelling. One transition — *Print and send confirmation of receipt* → *Determine necessity of stop advice* — accounts for **2,422 days of waiting across 791 occurrences, about 31% of all queue time in the process**. That is the obvious thing to fix, and it would have gone straight into the memo.

Then the arithmetic refused to close. Summing every gap between logged steps gives roughly **5.4 days per case** against a mean cycle of **59.1**. If the steps only account for five days, the other fifty-four are somewhere the log does not look.

`sql/09_cycle_time_decomposition.sql` settled it. The bottleneck is real, and it is 31% of a window worth 9% of the total — about **1.8 days of the 59**. A programme that opened with it would have reported a genuine improvement and moved the headline number almost not at all.

That query exists because the first version of this analysis was about to mislead me, and the test suite now fails if the worked window ever stops being the smallest of the three — because that is the sentence the memo's recommendation rests on.

## What the logged workflow does say

Worth having, provided it is sized correctly.

- **The process is more standard than it looks.** One path covers **49.7%** of cases; the top five cover **79.6%**. The tail is long but thin. Standardisation is not the problem.
- **116 cases (8.1%) have exactly one logged event.** A case opens, receipt is confirmed, nothing else is recorded. Either work is happening off-system or these are abandoned. Both answers matter; neither is visible here.
- **Rework is concentrated and small.** The explicit *Adjust confirmation of receipt* step appears in 37 cases, and in **29.7%** of those it runs more than once — a correction that itself needs correcting. One activity repeats **10 times** in a single case.
- **3.79 handoffs per case.** The slowest averages **73.7 hours**, with a worst case of **6,455 hours — 269 days** on one handoff.
- **29.3% of closed cases miss the date committed at opening**, by a mean of 30 days. Desk (38.3%) and e-mail (38.1%) are worst; e-mail breaches by a mean of **70.5 days**.
- **Step count predicts breach.** 7–9 step cases breach at **56.3%** against **15.1%** for 1–4 — and step count is visible on day three, while cycle time is only knowable at the end. Not monotone (10+ breaches at 32.6%), so a flag worth testing, not a scoring model.

## Structure

XES is an XML event-log format. The parse is thirty lines of `ElementTree` rather than a process-mining framework, which means the schema is ours: a `process_case` table and a `process_event` table carrying a **step number assigned at load time, ordered by timestamp**, so every transition query is an ordinary `LAG`/`LEAD` rather than a correlated subquery. Timestamps are normalised to offset-free ISO text, because SQLite compares `TEXT` lexicographically and a stray `+02:00` silently reorders a case.

| Path | Contents |
| --- | --- |
| `sql/00_data_quality.sql` | What is excluded and why. Runs first |
| `sql/01_process_overview.sql` | Volume, shape, cycle-time distribution |
| `sql/02_variants.sql` | Path variants and cumulative coverage |
| `sql/03_rework.sql` | Activities performed more than once per case |
| `sql/04_handoffs.sql` | Work-group handoff matrix with wait times |
| `sql/05_bottlenecks.sql` | Queue time by transition, ranked by total days |
| `sql/06_sla.sql` | Breach rate against the committed date, by channel |
| `sql/07_steps_vs_outcome.sql` | Does a longer case finish later? |
| `sql/08_automation_candidates.sql` | Volume-and-consistency screen |
| `sql/09_cycle_time_decomposition.sql` | **The one that changed the answer** |
| `model/process_transformation.xlsx` | 10 sheets, 49 live formulas, benefit case |
| `reports/transformation_memo.md` | One page, answer first |
| `tests/` | 17 tests |

## The workbook

Ten sheets. Blue is measured from the log, black is a live formula, yellow is an assumption to change. The **Benefit case** sheet is the point: it states benefits in **days of cycle time**, because the log carries no cost or headcount data and converting to money would be invention. It also carries a ceiling — *days saved if all time inside the logged workflow vanished* — so nobody can build a business case larger than the window allows.

The Cover sheet includes a self-check row: the three windows must sum to the cycle time, and it is a formula rather than a claim.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/get_data.py        # ~4 MB event log
python src/load_log.py        # 1,434 cases, 8,577 events into SQLite
python src/run_sql.py         # every analysis, printed and saved
python src/build_workbook.py
python src/build_docs.py
pytest                        # 17 tests
```

## Tests

Invariants rather than golden outputs: step numbers form a dense sequence from 1 in every case, steps are ordered by timestamp, timestamps are offset-free so text comparison is safe, no orphan events, variant shares are cumulative and bounded, no work group hands off to itself, waiting times are never negative, breach counts never exceed case counts, step bands cover exactly the timed population, and **the three cycle-time windows sum to the cycle**. Two tests guard the memo's conclusion directly — if the worked window ever stops being the smallest, the recommendation is wrong and the suite says so.

## What this cannot tell you

- **No cost or headcount data.** Benefits are days, not money.
- **No case outcome**, so "faster" is not known to be "better".
- **The two dark windows stay dark.** Their size is measurable; their contents are not.
- **2 cases end before they start**; 105 were still open at extract. Both are excluded from every timing figure rather than clamped to zero.
- **This is a public-sector case-handling process, not a banking one.** The domain differs. The method — decompose the clock before optimising any part of it — does not.

## Source

Real-life event log publicly released for process-mining research (receipt phase of an environmental permit application process, `receipt.xes`), redistributed in the [pm4py](https://github.com/pm4py/pm4py-core) test corpus. The log is marked `log_type = Real-life` in the file itself. Resources appear as pseudonyms (`Resource01`…); no personal identifiers.
