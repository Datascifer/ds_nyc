-- Injury share: crashes with at least one person injured or killed, per 1,000 crashes.
SELECT
    COALESCE(borough_filled, 'Not known')              AS borough,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes,
    ROUND(1000.0 * SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                              + COALESCE(number_of_persons_killed, 0) > 0
                           THEN 1 ELSE 0 END) / COUNT(*), 1) AS injury_per_1000
FROM crashes
GROUP BY 1
ORDER BY injury_per_1000 DESC;
