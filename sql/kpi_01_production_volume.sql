-- Cars built, by plant, model and day.
CREATE OR REPLACE VIEW kpi_01_production_volume AS
SELECT p.plant_name, v.model_name, f.completion_date,
       SUM(f.units_produced) AS units_produced
FROM fact_production f
JOIN dim_plant p ON p.plant_key = f.plant_key
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
GROUP BY p.plant_name, v.model_name, f.completion_date
