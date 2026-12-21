-- Severe crash: at least one person killed, or at least $severe_min_injured people injured.
SELECT
    year,
    COUNT(*)                                                         AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_killed, 0) > 0 THEN 1 ELSE 0 END) AS fatal_crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_killed, 0) > 0
              OR COALESCE(number_of_persons_injured, 0) >= $severe_min_injured
             THEN 1 ELSE 0 END)                                      AS severe_crashes,
    SUM(COALESCE(number_of_persons_killed, 0))                       AS persons_killed
FROM crashes
GROUP BY 1
ORDER BY 1;
