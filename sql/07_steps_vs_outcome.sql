-- Does a case with more steps finish later?
--
-- If it does, step count is a live early-warning signal: an operations team can
-- see it on day three, while cycle time is only knowable once the case is over.
WITH closed AS (
    SELECT
        c.case_id,
        julianday(c.actual_end)  - julianday(c.start_date)  AS cycle_days,
        julianday(c.actual_end)  - julianday(c.planned_end) AS days_late,
        (SELECT COUNT(*) FROM process_event e WHERE e.case_id = c.case_id) AS steps
    FROM process_case c
    WHERE c.actual_end IS NOT NULL
      AND julianday(c.actual_end) >= julianday(c.start_date)
)
SELECT
    CASE
        WHEN steps <= 4  THEN 'a. 1-4 steps'
        WHEN steps <= 6  THEN 'b. 5-6 steps'
        WHEN steps <= 9  THEN 'c. 7-9 steps'
        ELSE                  'd. 10+ steps'
    END                                                            AS step_band,
    COUNT(*)                                                       AS cases,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS pct_of_cases,
    ROUND(AVG(cycle_days), 1)                                      AS mean_cycle_days,
    ROUND(100.0 * SUM(CASE WHEN days_late > 0 THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                           AS breach_rate_pct
FROM closed
GROUP BY step_band
ORDER BY step_band;
