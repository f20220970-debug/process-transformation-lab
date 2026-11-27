# Front-to-back process review — case-handling workflow

**To:** Transformation sponsor
**Subject:** Where the 59 days go, and what to fix first
**Scope:** 1,434 cases, 8,577 events, 27 activities, 10 work groups, 48 people

---

## Answer first

**Do not start with the handoffs.**

Mean cycle time is **59.1 days**. It splits into three windows:

| Window | Days | Share |
| --- | --- | --- |
| **Intake** — case start to the first logged activity | 22.6 | **38%** |
| **Worked** — across every logged activity | 5.5 | **9%** |
| **Closure** — last logged activity to recorded end | 30.9 | **52%** |

Everything a conventional process review produces — variant analysis, handoff maps, queue times, rework counts — describes the **9%**. If every queue in the logged workflow were eliminated, every handoff removed and every rework loop closed, mean cycle time would fall from **59.1 days to 53.6**.

The other 91% of the clock is not instrumented at all. That is the finding.

This pattern holds in **every channel**: intake 37–44%, worked 9–14%, closure 43–54%. It is structural, not a quirk of one route.

## How this nearly went wrong

The bottleneck analysis came out clean and compelling. One transition — *Print and send confirmation of receipt* → *Determine necessity of stop advice* — accounts for **2,422 days of waiting across 791 occurrences, 31% of all queue time in the process**. It is the obvious thing to fix.

Then the arithmetic refused to close. Summing every gap between logged steps gives roughly **5.4 days per case**, against a mean cycle of **59.1**. If the steps only account for five days, the other fifty-four are somewhere the log does not look.

Decomposing the clock settled it. The 2,422-day bottleneck is real, and it is 31% of a window worth 9% of the total — about **1.8 days of the 59**.

A transformation programme that opened with that bottleneck would have reported a genuine improvement and moved the number almost not at all.

## What the logged workflow does say

Worth having, provided it is sized correctly.

**The process is more standard than it looks.** One path covers **49.7%** of cases and the top five cover **79.6%**. A long tail exists but it is thin. Standardisation is not the problem.

**116 cases — 8.1% — have exactly one logged event.** A case opens, receipt is confirmed, and nothing else is ever recorded against it. Either work is happening off-system or these cases are abandoned. Both answers matter and neither is visible here.

**Rework is concentrated and small.** *Determine necessity of stop advice* runs more than once in 59 cases, up to **10 times** in one. The explicit *Adjust confirmation of receipt* step appears in 37 cases, and in **29.7%** of those it runs more than once — a correction that itself needs correcting. Total wasted executions across the log: **about 240**, inside the 9% window.

**Handoffs average 3.79 per case.** The heaviest flow is Group 3 → Group 2 (992 handoffs, 11.6 hours mean wait). The slowest is Group 2 → Group 1: **73.7 hours mean**, with a worst case of **6,455 hours — 269 days** on a single handoff. That one case is worth pulling.

## Service levels

**29.3% of closed cases miss the date committed when the case opened**, by a mean of 30 days when they miss.

| Channel | Cases | Breach rate | Mean days late |
| --- | --- | --- | --- |
| Internet | 1,146 | 28.2% | 30.3 |
| Desk | 107 | **38.3%** | 35.5 |
| Post | 52 | 32.7% | 15.6 |
| e-mail | 21 | 38.1% | **70.5** |

The highest-volume channel performs best. e-mail is the worst on both counts — a small volume, but when it breaches it breaches by more than two months.

**Step count predicts breach.** Cases with 7–9 steps breach at **56.3%** against **15.1%** for cases with 1–4. That is usable: step count is visible on day three, while cycle time is only knowable once the case is finished. The relationship is not monotone — 10+ step cases breach at 32.6%, below the 7–9 band — so it is an early-warning flag worth testing, not a scoring model.

## Recommendation

1. **Instrument intake and closure before optimising anything.** Two thirds of the process is currently unmeasured. Until a timestamp exists for what happens in those windows, every benefit case built on this log is a case about 9% of the clock.
2. **Pull the 116 single-event cases.** The answer tells you whether this is a data-capture problem or an abandonment problem, and those need opposite responses.
3. **Then take the bottleneck.** *Print and send* → *Determine necessity* is a genuine 31% of queue time and a reasonable automation candidate — it is the highest-scoring step on volume and consistency, executed 1,300 times by 33 people. Expect about **1.8 days** of cycle time, and say so up front rather than letting the 2,422-day figure imply more.
4. **Put a flag on cases crossing six steps.** Breach risk roughly doubles. Test whether early intervention changes the outcome before building anything.

## What this cannot tell you

- **No cost or headcount data**, so benefits here are days of cycle time. Converting to money would be invention.
- **No case outcome**, so "faster" is not known to be "better".
- **The two dark windows are dark.** Their size is measurable; their contents are not.
- **2 cases end before they start** and 105 were still open at extract; both are excluded from every timing figure rather than clamped.
- **This is a public-sector case-handling process, not a banking one.** The domain differs. The method — decompose the clock before optimising any part of it — does not.
