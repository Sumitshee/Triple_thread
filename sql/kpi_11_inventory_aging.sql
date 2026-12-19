-- Extra: cars that are built but not sold, and how many days they have waited.
-- "Today" is the date of the newest change we have loaded.
CREATE OR REPLACE VIEW kpi_11_inventory_aging AS
SELECT v.vin, v.model_name, f.completion_date,
       DATE_DIFF('day', CAST(f.completion_date AS DATE), CAST(t.as_of AS DATE)) AS days_in_stock
FROM fact_production f
JOIN dim_vehicle v ON v.vehicle_key = f.vehicle_key
CROSS JOIN (SELECT MAX(d) AS as_of
            FROM (SELECT MAX(COALESCE(change_timestamp, completion_date)) AS d FROM fact_production
                  UNION ALL
                  SELECT MAX(COALESCE(change_timestamp, invoice_date)) FROM fact_sales) x) t
WHERE f.vehicle_key NOT IN (SELECT vehicle_key FROM fact_sales)
