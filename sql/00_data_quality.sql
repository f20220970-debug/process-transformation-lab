-- Data quality, run before anything else.
--
-- Three things in this log would quietly corrupt a cycle-time number if nobody
-- looked: cases that have not finished, cases whose recorded end precedes
-- their start, and cases whose committed date disagrees with the deadline
-- field. Each is counted here and excluded explicitly downstream rather than
-- disappearing into a WHERE clause.
SELECT
    COUNT(*)                                                      AS cases,
    SUM(actual_end IS NULL)                                       AS still_open,
    SUM(actual_end IS NOT NULL
        AND julianday(actual_end) < julianday(start_date))        AS ends_before_start,
    SUM(planned_end <> deadline)                                  AS planned_differs_from_deadline,
    SUM(planned_end IS NULL)                                      AS no_committed_date,
    -- Cases usable for cycle time: closed, and not time-travelling.
    SUM(actual_end IS NOT NULL
        AND julianday(actual_end) >= julianday(start_date))       AS usable_for_cycle_time
FROM process_case;
