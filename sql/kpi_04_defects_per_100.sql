-- Defects for every 100 inspected cars, by plant.
-- Only cars with defect data count. Day 1 orders have none, so check inspected_cars first.
CREATE OR REPLACE VIEW kpi_04_defects_per_100 AS
SELECT p.plant_name,
       SUM(f.units_produced) AS inspected_cars,
       SUM(f.defect_count) AS defects,
       ROUND(100.0 * SUM(f.defect_count) / SUM(f.units_produced), 2) AS defects_per_100
FROM fact_production f
JOIN dim_plant p ON p.plant_key = f.plant_key
WHERE f.defect_count IS NOT NULL AND f.units_produced > 0
GROUP BY p.plant_name
