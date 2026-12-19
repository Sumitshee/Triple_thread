-- Discount as a share of the gross price, by dealer.
CREATE OR REPLACE VIEW kpi_09_discount_rate AS
SELECT d.dealer_name,
       SUM(f.gross_amount) AS gross_amount,
       SUM(f.discount_amount) AS discount_amount,
       ROUND(100.0 * SUM(f.discount_amount) / SUM(f.gross_amount), 2) AS discount_rate_pct
FROM fact_sales f
JOIN dim_dealer d ON d.dealer_key = f.dealer_key
GROUP BY d.dealer_name
