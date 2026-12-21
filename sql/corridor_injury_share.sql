-- Corridor = normalised street name within one borough; small corridors are not ranked.
WITH on_corridor AS (
    SELECT collision_id, on_street AS street, borough_filled AS borough,
           number_of_persons_injured, number_of_persons_killed
    FROM crashes WHERE on_street IS NOT NULL AND borough_filled IS NOT NULL
    UNION
    SELECT collision_id, cross_street, borough_filled,
           number_of_persons_injured, number_of_persons_killed
    FROM crashes WHERE cross_street IS NOT NULL AND borough_filled IS NOT NULL
)
SELECT
    street,
    borough,
    COUNT(*)                                           AS crashes,
    SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                + COALESCE(number_of_persons_killed, 0) > 0
             THEN 1 ELSE 0 END)                        AS injury_crashes,
    ROUND(1000.0 * SUM(CASE WHEN COALESCE(number_of_persons_injured, 0)
                              + COALESCE(number_of_persons_killed, 0) > 0
                           THEN 1 ELSE 0 END) / COUNT(*), 1) AS injury_per_1000
FROM on_corridor
GROUP BY 1, 2
HAVING COUNT(*) >= $min_crashes
ORDER BY injury_per_1000 DESC;
