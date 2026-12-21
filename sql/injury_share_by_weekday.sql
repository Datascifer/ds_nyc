-- Injury share by day of week (0 = Monday).
SELECT
    weekday,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes
FROM crashes
GROUP BY 1
ORDER BY 1;
