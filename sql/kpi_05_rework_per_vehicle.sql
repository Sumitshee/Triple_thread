-- Rework hours for each inspected car, by plant.
-- Only cars with defect data count. Day 1 orders have none, so check inspected_cars first.
CREATE OR REPLACE VIEW kpi_05_rework_per_vehicle AS
SELECT p.plant_name,
       SUM(f.units_produced) AS inspected_cars,
       SUM(f.rework_hours) AS rework_hours,
       ROUND(SUM(f.rework_hours) / SUM(f.units_produced), 3) AS rework_hours_per_vehicle
FROM fact_production f
JOIN dim_plant p ON p.plant_key = f.plant_key
WHERE f.rework_hours IS NOT NULL AND f.units_produced > 0
GROUP BY p.plant_name
