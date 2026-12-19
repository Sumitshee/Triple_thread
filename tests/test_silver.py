"""Tests for bronze, the rules and the silver merge."""
import pandas as pd
import pytest

import bronze
import silver
from conftest import BAD


def load(lake, *batches):
    for batch in batches:
        rows = bronze.run(lake, batch)
        counts = silver.run(lake, batch, rows, bronze.is_snapshot(rows))
    return {c["source"]: c for c in counts}


def active(lake, table):
    df = lake.read(f"silver/{table}")
    df = df[~df["is_deleted"]]
    return df[df["status"] == "COMPLETED"] if table == "production_order" else df


def test_active_rows_after_each_day(lake):
    for batch, orders, sales in [("day1", 18, 13), ("day2", 20, 14), ("day3", 19, 15)]:
        load(lake, batch)
        assert len(active(lake, "production_order")) == orders
        assert len(active(lake, "sales_line")) == sales


def test_cdc_counts_match_the_readme(lake):
    def ops(c):
        return c["inserted"], c["updated"], c["deleted"], c["quarantined"], c["duplicates"]
    day2 = load(lake, "day1", "day2")
    assert ops(day2["fact_production"]) == (2, 1, 0, 0, 0)
    assert ops(day2["fact_sales"]) == (2, 1, 1, 0, 0)
    day3 = load(lake, "day3")
    assert ops(day3["fact_production"]) == (0, 2, 1, 0, 0)
    assert ops(day3["fact_sales"]) == (2, 1, 1, 0, 0)


def test_renamed_columns_and_codes_are_standard(lake):
    load(lake, "day1")
    sale = lake.read("silver/sales_line").iloc[0]
    assert (sale["units_sold"], sale["gross_amount"]) == (1, 1350000)
    assert set(lake.read("silver/production_order")["status"]) == {"COMPLETED", "IN_PROGRESS"}


def test_update_changes_the_row_and_keeps_day1_values(lake):
    load(lake, "day1", "day2")
    order = lake.read("silver/production_order").set_index("production_order_id").loc["PO00006"]
    assert order["actual_hours"] == 19.4                 # new value from Day 2
    assert order["standard_hours"] == 16                 # only Day 1 has it
    assert order["actual_start"] == pd.Timestamp("2026-10-06 09:00")


def test_delete_is_soft(lake):
    load(lake, "day1", "day2")
    sale = lake.read("silver/sales_line").set_index("invoice_id").loc["INV00008"]
    assert sale["is_deleted"] and sale["batch_id"] == "day2"


def test_every_bad_row_gets_its_reason(lake):
    counts = load(lake, "day1", "day2", "day3", BAD)
    q = lake.read("silver/quarantine")
    assert sorted(q["error_reason"]) == sorted([
        "INVALID_VIN", "UNKNOWN_OPERATION", "UNKNOWN_KEY", "MISSING_KEY", "NET_MISMATCH", "NEG_AMOUNT",
        "UNSUPPORTED_CURRENCY", "SALE_BEFORE_BUILD", "BAD_VALUE", "DUPLICATE_ROW", "STALE_CHANGE"])
    for c in counts.values():
        assert c["received"] == sum(c[k] for k in ["inserted", "updated", "deleted", "quarantined", "duplicates"])


def test_newest_change_wins_inside_one_batch(lake):
    load(lake, "day1")
    rows = bronze.run(lake, "day2")
    newer = rows["fact_sales"].iloc[[2]].assign(
        change_timestamp="2026-12-16T10:00:00", discount_amount="60000", net_sales_amount="1290000")
    rows["fact_sales"] = pd.concat([newer, rows["fact_sales"]], ignore_index=True)  # newest comes first
    silver.run(lake, "day2", rows, snapshot=False)
    sale = lake.read("silver/sales_line").set_index("invoice_id").loc["INV00005"]
    assert sale["discount_amount"] == 60000


def test_missing_column_stops_the_batch(lake):
    rows = bronze.run(lake, "day1")
    rows["dealer_sales"] = rows["dealer_sales"].drop(columns="vin")
    with pytest.raises(ValueError, match="vin"):
        silver.run(lake, "day1", rows, snapshot=True)
