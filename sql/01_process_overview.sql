-- What the process looks like at a glance: volume, shape and cycle time.
WITH steps AS (
    SELECT case_id, COUNT(*) AS n_steps FROM process_event GROUP BY case_id
),
closed AS (
    SELECT case_id, julianday(actual_end) - julianday(start_date) AS days
    FROM process_case
    WHERE actual_end IS NOT NULL
      AND julianday(actual_end) >= julianday(start_date)
)
SELECT
    (SELECT COUNT(*) FROM process_case)                        AS cases,
    (SELECT COUNT(*) FROM process_event)                       AS events,
    (SELECT COUNT(DISTINCT activity) FROM process_event)       AS activities,
    (SELECT COUNT(DISTINCT work_group) FROM process_event)     AS work_groups,
    (SELECT COUNT(DISTINCT resource) FROM process_event)       AS people,
    (SELECT ROUND(AVG(n_steps), 2) FROM steps)                 AS avg_steps_per_case,
    (SELECT MAX(n_steps) FROM steps)                           AS max_steps_in_one_case,
    (SELECT COUNT(*) FROM closed)                              AS closed_cases,
    (SELECT ROUND(AVG(days), 1) FROM closed)                   AS mean_cycle_days,
    -- Median via the middle row, because SQLite has no percentile function.
    (SELECT ROUND(days, 1) FROM closed ORDER BY days
     LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM closed))         AS median_cycle_days,
    (SELECT ROUND(days, 1) FROM closed ORDER BY days DESC
     LIMIT 1 OFFSET (SELECT COUNT(*) / 10 FROM closed))        AS p90_cycle_days,
    (SELECT ROUND(MAX(days), 1) FROM closed)                   AS max_cycle_days;
