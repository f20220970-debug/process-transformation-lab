-- Path variants: how many distinct routes does a case actually take?
--
-- The number that matters to a transformation team is not the count but the
-- coverage: if a handful of variants cover most of the volume, standardise and
-- automate those. If the tail is fat, the process is not one process.
WITH paths AS (
    SELECT
        case_id,
        GROUP_CONCAT(activity, ' > ') AS variant
    FROM (SELECT case_id, step, activity FROM process_event ORDER BY case_id, step)
    GROUP BY case_id
),
ranked AS (
    SELECT
        variant,
        COUNT(*) AS cases,
        ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_cases,
        ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) AS rank
    FROM paths
    GROUP BY variant
)
SELECT
    rank,
    cases,
    pct_of_cases,
    ROUND(SUM(pct_of_cases) OVER (ORDER BY rank), 2) AS cumulative_pct,
    -- Full paths are long; the memo quotes them, the table keeps them readable.
    CASE WHEN LENGTH(variant) > 90 THEN SUBSTR(variant, 1, 87) || '...'
         ELSE variant END AS variant
FROM ranked
ORDER BY rank
LIMIT 12;
