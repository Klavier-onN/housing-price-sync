WITH bands(band_tenths, band_name) AS (
    VALUES (0, '严格：仅100.0持平'),
           (1, '宽松：99.9至100.1持平')
), classified AS (
    SELECT o.month, o.city, b.band_tenths, b.band_name,
           CASE WHEN o.new_tenths > 1000 + b.band_tenths THEN 1
                WHEN o.new_tenths < 1000 - b.band_tenths THEN -1 ELSE 0 END AS new_direction,
           CASE WHEN o.resale_tenths > 1000 + b.band_tenths THEN 1
                WHEN o.resale_tenths < 1000 - b.band_tenths THEN -1 ELSE 0 END AS resale_direction
    FROM observations AS o CROSS JOIN bands AS b
)
SELECT month, band_tenths, band_name, COUNT(*) AS cities,
       SUM(CASE WHEN new_direction = 1 THEN 1 ELSE 0 END) AS new_up,
       SUM(CASE WHEN new_direction = -1 THEN 1 ELSE 0 END) AS new_down,
       SUM(CASE WHEN new_direction = 0 THEN 1 ELSE 0 END) AS new_flat,
       SUM(CASE WHEN resale_direction = 1 THEN 1 ELSE 0 END) AS resale_up,
       SUM(CASE WHEN resale_direction = -1 THEN 1 ELSE 0 END) AS resale_down,
       SUM(CASE WHEN resale_direction = 0 THEN 1 ELSE 0 END) AS resale_flat,
       SUM(CASE WHEN new_direction = 1 AND resale_direction = 1 THEN 1 ELSE 0 END) AS both_up,
       SUM(CASE WHEN new_direction = -1 AND resale_direction = -1 THEN 1 ELSE 0 END) AS both_down,
       SUM(CASE WHEN new_direction * resale_direction = -1 THEN 1 ELSE 0 END) AS opposite,
       SUM(CASE WHEN new_direction = 0 OR resale_direction = 0 THEN 1 ELSE 0 END) AS has_flat
FROM classified
GROUP BY month, band_tenths, band_name
ORDER BY month, band_tenths;
