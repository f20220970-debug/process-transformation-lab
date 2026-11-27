-- Handoffs between work groups: every point where a case changes hands.
--
-- In a front-to-back process each handoff is a queue, a context loss and a
-- place for a case to stall. Counting them per case is the single most useful
-- number for deciding where to merge steps.
WITH seq AS (
    SELECT
        case_id,
        work_group,
        LAG(work_group) OVER (PARTITION BY case_id ORDER BY step) AS prev_group,
        LAG(ts)         OVER (PARTITION BY case_id ORDER BY step) AS prev_ts,
        ts
    FROM process_event
),
moves AS (
    SELECT
        prev_group AS from_group,
        work_group AS to_group,
        (julianday(ts) - julianday(prev_ts)) * 24 AS wait_hours
    FROM seq
    WHERE prev_group IS NOT NULL AND prev_group <> work_group
)
SELECT
    from_group,
    to_group,
    COUNT(*)                                            AS handoffs,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_of_all_handoffs,
    ROUND(AVG(wait_hours), 1)                           AS mean_wait_hours,
    ROUND(MAX(wait_hours), 1)                           AS max_wait_hours
FROM moves
GROUP BY from_group, to_group
ORDER BY handoffs DESC
LIMIT 15;
