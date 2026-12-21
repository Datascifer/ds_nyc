-- One row per calendar day: input to the count model in notebook 06.
SELECT
    CAST(date AS DATE)                                 AS day,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes
FROM crashes
GROUP BY 1
ORDER BY 1;
