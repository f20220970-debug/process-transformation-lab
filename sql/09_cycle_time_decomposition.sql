-- Where the 59 days actually go.
--
-- This query exists because the bottleneck analysis was about to mislead me.
-- Summing the gaps between logged steps gives roughly 5 days per case, against
-- a mean cycle time of 59. The arithmetic does not close, which means most of
-- the elapsed time is not between the steps -- it is before the first one and
-- after the last.
--
-- Splitting the clock into three windows settles it, and changes the
-- recommendation: optimising handoffs competes for the smallest of the three.
WITH bounds AS (
    SELECT case_id, MIN(ts) AS first_event, MAX(ts) AS last_event
    FROM process_event
    GROUP BY case_id
),
closed AS (
    SELECT
        c.case_id,
        c.channel,
        julianday(b.first_event) - julianday(c.start_date)  AS intake_days,
        julianday(b.last_event)  - julianday(b.first_event) AS worked_days,
        julianday(c.actual_end)  - julianday(b.last_event)  AS closure_days,
        julianday(c.actual_end)  - julianday(c.start_date)  AS cycle_days
    FROM process_case c
    JOIN bounds b ON b.case_id = c.case_id
    WHERE c.actual_end IS NOT NULL
      AND julianday(c.actual_end) >= julianday(c.start_date)
)
SELECT
    'all channels'                                   AS scope,
    COUNT(*)                                         AS cases,
    ROUND(AVG(cycle_days), 1)                        AS mean_cycle_days,
    ROUND(AVG(intake_days), 1)                       AS mean_intake_days,
    ROUND(AVG(worked_days), 1)                       AS mean_worked_days,
    ROUND(AVG(closure_days), 1)                      AS mean_closure_days,
    ROUND(100.0 * AVG(intake_days)  / AVG(cycle_days), 1) AS pct_intake,
    ROUND(100.0 * AVG(worked_days)  / AVG(cycle_days), 1) AS pct_worked,
    ROUND(100.0 * AVG(closure_days) / AVG(cycle_days), 1) AS pct_closure
FROM closed

UNION ALL

SELECT
    channel,
    COUNT(*),
    ROUND(AVG(cycle_days), 1),
    ROUND(AVG(intake_days), 1),
    ROUND(AVG(worked_days), 1),
    ROUND(AVG(closure_days), 1),
    ROUND(100.0 * AVG(intake_days)  / AVG(cycle_days), 1),
    ROUND(100.0 * AVG(worked_days)  / AVG(cycle_days), 1),
    ROUND(100.0 * AVG(closure_days) / AVG(cycle_days), 1)
FROM closed
GROUP BY channel
ORDER BY cases DESC;
