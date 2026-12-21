-- Crashes and injury share for each calendar month of the period (season view).
SELECT
    make_date(year, month, 1)                          AS month_start,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes
FROM crashes
GROUP BY 1
ORDER BY 1;
