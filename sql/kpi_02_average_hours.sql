-- Average hours to build one car, by plant. Rows with zero units are left out.
CREATE OR REPLACE VIEW kpi_02_average_hours AS
SELECT p.plant_name,
       SUM(f.units_produced) AS units_produced,
       ROUND(SUM(f.actual_hours) / SUM(f.units_produced), 2) AS average_hours
FROM fact_production f
JOIN dim_plant p ON p.plant_key = f.plant_key
WHERE f.units_produced > 0
GROUP BY p.plant_name
