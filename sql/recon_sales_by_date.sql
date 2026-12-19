-- Net money by invoice date and currency, silver against gold.
CREATE OR REPLACE VIEW recon_sales_by_date AS
SELECT COALESCE(s.invoice_date, g.invoice_date) AS invoice_date,
       COALESCE(s.currency, g.currency) AS currency,
       s.lines AS silver_lines, g.lines AS gold_lines, s.net AS silver_net, g.net AS gold_net,
       COALESCE(s.net, 0) - COALESCE(g.net, 0) AS difference
FROM (SELECT invoice_date, currency, COUNT(*) AS lines, SUM(net_sales_amount) AS net
      FROM silver_sales_line WHERE NOT is_deleted GROUP BY invoice_date, currency) s
FULL OUTER JOIN (SELECT invoice_date, currency, COUNT(*) AS lines, SUM(net_sales_amount) AS net
      FROM fact_sales GROUP BY invoice_date, currency) g
  ON s.invoice_date = g.invoice_date AND s.currency = g.currency
