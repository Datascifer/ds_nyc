-- First listed contributing factor. 'Unspecified' is reported as its own category.
SELECT
    COALESCE(contributing_factor_vehicle_1, 'Blank')   AS factor,
    COUNT(*)                                           AS crashes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_crashes
FROM crashes
GROUP BY 1
ORDER BY crashes DESC
LIMIT 15;
