-- Which steps are worth automating first.
--
-- The screening rule is deliberately mechanical: high volume, handled by few
-- people, consistently fast, and rarely the last thing to happen in a case.
-- A step that is frequent, uniform and quick is a step a human is adding
-- little to. This ranks candidates; it does not decide anything.
WITH durations AS (
    SELECT
        activity,
        resource,
        work_group,
        (julianday(ts) - julianday(
            LAG(ts) OVER (PARTITION BY case_id ORDER BY step))) * 24 AS hours_since_prev
    FROM process_event
),
agg AS (
    SELECT
        activity,
        COUNT(*)                                   AS executions,
        COUNT(DISTINCT resource)                   AS people_doing_it,
        COUNT(DISTINCT work_group)                 AS groups_doing_it,
        AVG(hours_since_prev)                      AS mean_hours,
        -- Population standard deviation, written out because SQLite has no STDDEV.
        SQRT(AVG(hours_since_prev * hours_since_prev)
             - AVG(hours_since_prev) * AVG(hours_since_prev)) AS sd_hours
    FROM durations
    WHERE hours_since_prev IS NOT NULL
    GROUP BY activity
    HAVING COUNT(*) >= 50
)
SELECT
    activity,
    executions,
    people_doing_it,
    groups_doing_it,
    ROUND(mean_hours, 2)                                       AS mean_hours_since_prev,
    ROUND(sd_hours / NULLIF(mean_hours, 0), 2)                 AS coefficient_of_variation,
    -- Rank on volume and consistency together: frequent and predictable first.
    ROUND(executions / (1 + sd_hours / NULLIF(mean_hours, 0)), 0) AS automation_score
FROM agg
ORDER BY automation_score DESC;
