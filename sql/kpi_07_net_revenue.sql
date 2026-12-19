-- Net revenue, by dealer and month.
CREATE OR REPLACE VIEW kpi_07_net_revenue AS
SELECT d.dealer_name, f.year_month, f.currency,
       SUM(f.net_sales_amount) AS net_revenue
FROM fact_sales f
JOIN dim_dealer d ON d.dealer_key = f.dealer_key
GROUP BY d.dealer_name, f.year_month, f.currency
