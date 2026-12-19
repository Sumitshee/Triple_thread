"""Reconciliation: do source, silver and gold hold the same rows and the same totals?  (Phase 4)

The source side is counted again from the raw bronze rows. It does not use the silver tables
(only the list of rejected rows), so a mistake in the silver merge shows up as a difference.
"""
import pandas as pd

from silver import replace_batch

#        name          Day 1 file               Day 2/3 file       key columns
CHECKS = {
    "production": ("production_orders_cdc", "fact_production", ["production_order_id", "vin"]),
    "sales": ("dealer_sales", "fact_sales", ["invoice_id", "invoice_line_no"]),
}
TOTAL_COLUMN = {"production": "actual_hours", "sales": "net_sales_amount"}


def run(lake, batch):
    """Writes one line per fact for this batch. Returns the lines."""
    silver = {"production": lake.read("silver/production_order"), "sales": lake.read("silver/sales_line")}
    report = []
    for name, (day1_file, cdc_file, key) in CHECKS.items():
        total = TOTAL_COLUMN[name]

        source_rows, source_total = count_source(lake, batch, day1_file, cdc_file, key, total)

        rows = silver[name][~silver[name]["is_deleted"]]
        if name == "production":
            rows = rows[rows["status"] == "COMPLETED"]
        gold = lake.read(f"gold/fact_{name}")

        report.append({
            "batch_id": batch,
            "fact": name,
            "source_rows": source_rows,
            "silver_rows": len(rows),
            "gold_rows": len(gold),
            "total_column": total,
            "source_total": round(source_total, 2),
            "silver_total": round(float(rows[total].sum()), 2),
            "gold_total": round(float(gold[total].sum()), 2),
        })
    for line in report:
        line["row_difference"] = abs(line["source_rows"] - line["silver_rows"]) + \
                                 abs(line["silver_rows"] - line["gold_rows"])
        line["total_difference"] = round(abs(line["source_total"] - line["silver_total"]) +
                                         abs(line["silver_total"] - line["gold_total"]), 2)

    replace_batch(lake, "gold/recon_report", batch, pd.DataFrame(report))
    return report


def count_source(lake, batch, day1_file, cdc_file, key, total):
    """Plays all raw changes up to this batch in order, in a plain dictionary."""
    raw = [lake.read(f"bronze/{day1_file}"), lake.read(f"bronze/{cdc_file}")]
    raw = pd.concat([df for df in raw if not df.empty])
    raw = raw[raw["batch_id"].map(batch_number) <= batch_number(batch)]
    raw["order"] = raw["batch_id"].map(batch_number)
    sort_by = [c for c in ["order", "change_timestamp", "source_row"] if c in raw]

    quarantine = lake.read("silver/quarantine")
    rejected = set() if quarantine.empty else set(
        zip(quarantine["batch_id"], quarantine["source_file"], quarantine["source_row"]))

    live = {}
    for row in raw.sort_values(sort_by).to_dict("records"):
        if (row["batch_id"], row["source_file"], row["source_row"]) in rejected:
            continue
        row_key = tuple(str(row[k]).strip().upper() for k in key)
        if row.get("operation") == "DELETE" or row.get("status") == "In Progress":
            live.pop(row_key, None)
        else:
            live[row_key] = float(row[total])
    return len(live), sum(live.values())


def batch_number(batch):
    """day2 -> 2, day4_bad_rows_test -> 4"""
    digits = batch.removeprefix("day").split("_")[0]
    if not batch.startswith("day") or not digits.isdigit():
        raise ValueError(f"Batch names must look like day1, day2, ... but got '{batch}'")
    return int(digits)
