-- On-time delivery against the date committed when the case opened.
--
-- Closed, non-negative-duration cases only; see 00_data_quality.sql for what
-- that excludes and why.
WITH closed AS (
    SELECT
        c.case_id,
        c.channel,
        c.department,
        julianday(c.actual_end)  - julianday(c.start_date)  AS cycle_days,
        julianday(c.planned_end) - julianday(c.start_date)  AS committed_days,
        julianday(c.actual_end)  - julianday(c.planned_end) AS days_late,
        (SELECT COUNT(*) FROM process_event e WHERE e.case_id = c.case_id) AS steps
    FROM process_case c
    WHERE c.actual_end IS NOT NULL
      AND julianday(c.actual_end) >= julianday(c.start_date)
)
SELECT
    channel,
    COUNT(*)                                                      AS cases,
    ROUND(AVG(cycle_days), 1)                                     AS mean_cycle_days,
    ROUND(AVG(committed_days), 1)                                 AS mean_committed_days,
    SUM(CASE WHEN days_late > 0 THEN 1 ELSE 0 END)                AS breached,
    ROUND(100.0 * SUM(CASE WHEN days_late > 0 THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                          AS breach_rate_pct,
    ROUND(AVG(CASE WHEN days_late > 0 THEN days_late END), 1)     AS mean_days_late_when_breached,
    ROUND(AVG(steps), 2)                                          AS mean_steps
FROM closed
GROUP BY channel
ORDER BY cases DESC;
