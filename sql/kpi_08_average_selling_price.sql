-- Average price really paid for one car, by model.
CREATE OR REPLACE VIEW kpi_08_average_selling_price AS
SELECT v.model_name,
       SUM(f.units_sold) AS units_sold,
       ROUND(SUM(f.net_sales_amount) / SUM(f.units_sold), 2) AS average_selling_price
FROM fact_sales f
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
WHERE f.units_sold > 0
GROUP BY v.model_name
