-- Share of inspected cars that passed first time, by plant.
-- Only cars with defect data count. Day 1 orders have none, so check inspected_cars first.
CREATE OR REPLACE VIEW kpi_03_first_pass_yield AS
SELECT p.plant_name,
       COUNT(f.first_pass_flag) AS inspected_cars,
       SUM(f.first_pass_flag) AS passed_first_time,
       ROUND(100.0 * SUM(f.first_pass_flag) / COUNT(f.first_pass_flag), 2) AS first_pass_yield_pct
FROM fact_production f
JOIN dim_plant p ON p.plant_key = f.plant_key
WHERE f.first_pass_flag IS NOT NULL
GROUP BY p.plant_name
