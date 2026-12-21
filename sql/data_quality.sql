-- What is missing, so every limit can be stated next to the number it affects.
SELECT
    COUNT(*)                                                             AS crashes,
    SUM(CASE WHEN NOT has_coords THEN 1 ELSE 0 END)                      AS no_usable_coordinates,
    SUM(CASE WHEN borough IS NULL THEN 1 ELSE 0 END)                     AS borough_blank_in_source,
    SUM(CASE WHEN borough_filled IS NULL THEN 1 ELSE 0 END)              AS borough_still_unknown,
    SUM(CASE WHEN hour IS NULL THEN 1 ELSE 0 END)                        AS no_time,
    SUM(CASE WHEN on_street IS NOT NULL AND cross_street IS NOT NULL
             THEN 1 ELSE 0 END)                                          AS has_intersection,
    SUM(CASE WHEN contributing_factor_vehicle_1 = 'Unspecified' THEN 1 ELSE 0 END) AS factor_unspecified,
    SUM(CASE WHEN vehicle_group_1 = 'Not recorded' THEN 1 ELSE 0 END)    AS vehicle_not_recorded
FROM crashes;
