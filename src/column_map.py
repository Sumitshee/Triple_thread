"""Describes every file and every silver table. No logic here, only settings.  (Phase 2)"""

# Types of the silver columns. A column that is not listed here is text.
WHOLE_NUMBERS = ["units_produced", "units_sold", "invoice_line_no", "defect_count", "first_pass_flag",
                 "model_year", "daily_capacity_units", "date_key", "day", "month", "quarter", "year", "week"]
DECIMALS = ["standard_hours", "actual_hours", "rework_hours",
            "gross_amount", "discount_amount", "net_sales_amount"]
DATES = ["planned_start", "planned_completion", "actual_start", "actual_completion", "completion_date",
         "invoice_date", "full_date", "change_timestamp", "ingested_at"]

# Text columns that we write in UPPERCASE so that "pl01" and "PL01" are the same plant.
CODES = ["vin", "production_order_id", "invoice_id", "plant_code", "dealer_code", "model_code",
         "primary_defect_code", "currency", "status", "operation"]

# Audit columns: added to every row, so each number can be traced back to a file and line.
AUDIT = ["batch_id", "source_file", "source_row", "ingested_at"]
CDC = ["operation", "change_timestamp", "is_deleted"]

# Silver tables: the key that makes a row unique, and the business columns.
TABLES = {
    "vehicle": {"key": ["vin"],
                "columns": ["vin", "model_code", "variant", "engine_type", "fuel_type", "model_year"]},
    "plant": {"key": ["plant_code"],
              "columns": ["plant_code", "plant_name", "city", "state", "country", "daily_capacity_units"]},
    "dealer": {"key": ["dealer_code"],
               "columns": ["dealer_code", "dealer_name", "region", "city", "state"]},
    "model": {"key": ["model_code"],
              "columns": ["model_code", "model_name", "body_type", "engine_type", "fuel_type"]},
    "calendar": {"key": ["date_key"],
                 "columns": ["date_key", "full_date", "day", "month", "quarter", "year", "week", "day_name"]},
    "production_order": {"key": ["production_order_id", "vin"],
                         "columns": ["production_order_id", "vin", "plant_code", "planned_start",
                                     "planned_completion", "actual_start", "actual_completion",
                                     "completion_date", "status", "units_produced", "standard_hours",
                                     "actual_hours", "rework_hours", "defect_count",
                                     "primary_defect_code", "first_pass_flag"]},
    "sales_line": {"key": ["invoice_id", "invoice_line_no"],
                   "columns": ["invoice_id", "invoice_line_no", "vin", "dealer_code", "invoice_date",
                               "units_sold", "gross_amount", "discount_amount", "net_sales_amount",
                               "currency"]},
}

# Files: file name -> the silver table it fills, and the columns that have another name there.
# Production comes before sales, because a sale is checked against the build date.
SNAPSHOT_FILES = {
    "vehicle_master": {"table": "vehicle", "rename": {}},
    "plant_master": {"table": "plant", "rename": {}},
    "dealer_master": {"table": "dealer", "rename": {}},
    "model_catalog": {"table": "model", "rename": {}},
    "calendar": {"table": "calendar", "rename": {}},
    "production_orders_cdc": {"table": "production_order", "rename": {}},
    "dealer_sales": {"table": "sales_line",
                     "rename": {"quantity": "units_sold", "gross_sales_amount": "gross_amount"}},
}
CDC_FILES = {
    "fact_production": {"table": "production_order", "rename": {}},
    "fact_sales": {"table": "sales_line", "rename": {}},
}
FILES = {**SNAPSHOT_FILES, **CDC_FILES}

# Columns a file does not have by design. Any OTHER missing column stops the batch.
NOT_IN_FILE = {
    "production_orders_cdc": ["completion_date", "rework_hours", "defect_count",
                              "primary_defect_code", "first_pass_flag"],
    "fact_production": ["planned_start", "planned_completion", "actual_start", "actual_completion",
                        "status", "standard_hours"],
}

# Day 2/3 files do not send these, so we keep the values we already have from Day 1.
CARRY_OVER = ["planned_start", "planned_completion", "actual_start", "actual_completion", "standard_hours"]
