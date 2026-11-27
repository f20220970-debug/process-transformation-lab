-- Rework: activities a case performs more than once.
--
-- Rework is the cheapest thing a transformation programme can remove, because
-- nobody wanted it in the first place. Two kinds are separated here: an
-- activity simply repeating, and the process's own explicit "Adjust" steps,
-- which exist only because something upstream was wrong.
WITH per_case_activity AS (
    SELECT case_id, activity, COUNT(*) AS times
    FROM process_event
    GROUP BY case_id, activity
)
SELECT
    activity,
    COUNT(*)                                                   AS cases_touching,
    SUM(times)                                                 AS total_executions,
    SUM(CASE WHEN times > 1 THEN 1 ELSE 0 END)                 AS cases_with_repeat,
    ROUND(100.0 * SUM(CASE WHEN times > 1 THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                       AS pct_cases_repeating,
    SUM(times) - COUNT(*)                                      AS wasted_executions,
    MAX(times)                                                 AS worst_case_repeats,
    CASE WHEN activity LIKE '%Adjust%' THEN 'explicit rework step'
         ELSE '' END                                           AS note
FROM per_case_activity
GROUP BY activity
HAVING SUM(times) - COUNT(*) > 0
ORDER BY wasted_executions DESC;
