-- Invoice lines and net money: source = silver = gold, after each batch.
CREATE OR REPLACE VIEW recon_sales AS
SELECT batch_id, source_rows, silver_rows, gold_rows, row_difference,
       source_total AS source_net, silver_total AS silver_net, gold_total AS gold_net, total_difference
FROM recon_report
WHERE fact = 'sales'
