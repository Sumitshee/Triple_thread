-- Every file: received = inserted + updated + deleted + quarantined + duplicates.
CREATE OR REPLACE VIEW recon_cdc AS
SELECT batch_id, source, received, inserted, updated, deleted, quarantined, duplicates,
       received - inserted - updated - deleted - quarantined - duplicates AS difference
FROM silver_cdc_log
