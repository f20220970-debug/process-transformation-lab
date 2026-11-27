-- Where the time goes: waiting time between one step and the next.
--
-- Cycle time is almost never work time. This splits the gap between
-- consecutive steps by the transition that produced it, so the question
-- "where do cases sit" has an answer with a name attached.
WITH gaps AS (
    SELECT
        LAG(activity) OVER (PARTITION BY case_id ORDER BY step) AS from_activity,
        activity                                                AS to_activity,
        (julianday(ts) - julianday(
            LAG(ts) OVER (PARTITION BY case_id ORDER BY step))) AS wait_days
    FROM process_event
)
SELECT
    from_activity,
    to_activity,
    COUNT(*)                                      AS transitions,
    ROUND(AVG(wait_days), 2)                      AS mean_wait_days,
    ROUND(MAX(wait_days), 1)                      AS max_wait_days,
    -- Total days the process spends on this one transition across the log:
    -- the number that decides what is worth fixing first.
    ROUND(SUM(wait_days), 0)                      AS total_days_waiting
FROM gaps
WHERE wait_days IS NOT NULL
GROUP BY from_activity, to_activity
HAVING COUNT(*) >= 20
ORDER BY total_days_waiting DESC
LIMIT 15;
