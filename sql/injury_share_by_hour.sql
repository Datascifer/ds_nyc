-- Injury share by hour of day, weekdays (Mon-Fri) and weekends separately.
SELECT
    hour,
    CASE WHEN is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes
FROM crashes
WHERE hour IS NOT NULL
GROUP BY 1, 2
ORDER BY 2, 1;
