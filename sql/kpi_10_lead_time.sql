-- Days from built to sold. One row per car: a car sold again counts only once (first sale).
CREATE OR REPLACE VIEW kpi_10_lead_time AS
SELECT v.vin, v.model_name, b.completion_date, s.first_invoice_date,
       DATE_DIFF('day', CAST(b.completion_date AS DATE), CAST(s.first_invoice_date AS DATE)) AS lead_time_days
FROM (SELECT vehicle_key, MAX(completion_date) AS completion_date
      FROM fact_production GROUP BY vehicle_key) b
JOIN (SELECT vehicle_key, MIN(invoice_date) AS first_invoice_date
      FROM fact_sales WHERE units_sold > 0 GROUP BY vehicle_key) s ON s.vehicle_key = b.vehicle_key
JOIN dim_vehicle v ON v.vehicle_key = b.vehicle_key
WHERE v.vehicle_key <> -1
