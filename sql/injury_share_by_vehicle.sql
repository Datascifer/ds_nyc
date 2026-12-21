-- Injury share by the type of the first vehicle listed, after text cleaning (src/text.py).
WITH g AS (
    SELECT vehicle_group_1, COUNT(*) AS n FROM crashes GROUP BY 1
)
SELECT
    CASE WHEN g.n >= $min_crashes THEN c.vehicle_group_1 ELSE 'Other / unclear' END AS vehicle_group,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes
FROM crashes c JOIN g USING (vehicle_group_1)
GROUP BY 1
ORDER BY crashes DESC;
