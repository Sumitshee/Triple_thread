-- Cars sold, by model, dealer, region and month.
CREATE OR REPLACE VIEW kpi_06_vehicles_sold AS
SELECT v.model_name, d.dealer_name, d.region, f.year_month,
       SUM(f.units_sold) AS units_sold
FROM fact_sales f
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
JOIN dim_dealer d ON d.dealer_key = f.dealer_key
GROUP BY v.model_name, d.dealer_name, d.region, f.year_month
