-- Completed orders: source = silver = gold, after each batch.
CREATE OR REPLACE VIEW recon_production AS
SELECT batch_id, source_rows, silver_rows, gold_rows, row_difference,
       source_total AS source_hours, silver_total AS silver_hours, gold_total AS gold_hours, total_difference
FROM recon_report
WHERE fact = 'production'
