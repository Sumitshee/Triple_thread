"""Tests for the star schema, reconciliation, replay and the watermark."""
import pandas as pd
import pytest

from conftest import BAD
from handler import run_load

TABLES = ["silver/production_order", "silver/sales_line", "silver/quarantine", "silver/cdc_log",
          "gold/dim_date", "gold/dim_vehicle", "gold/dim_plant", "gold/dim_dealer", "gold/dim_defect",
          "gold/fact_production", "gold/fact_sales", "gold/recon_report"]


def test_gold_rows_and_totals_balance_after_each_day(lake):
    for batch, orders, sales in [("day1", 18, 13), ("day2", 20, 14), ("day3", 19, 15)]:
        result = run_load(lake, batch)
        assert result["balanced"]
        assert len(lake.read("gold/fact_production")) == orders
        assert len(lake.read("gold/fact_sales")) == sales


def test_replay_changes_nothing(lake):
    run_load(lake, "day1")
    run_load(lake, "day2")
    before = {t: lake.read(t).drop(columns="ingested_at", errors="ignore") for t in TABLES}
    run_load(lake, "day2")
    for table in TABLES:
        after = lake.read(table).drop(columns="ingested_at", errors="ignore")
        pd.testing.assert_frame_equal(before[table], after)


def test_older_batch_is_refused_and_a_gap_is_an_error(lake):
    run_load(lake, "day1")
    with pytest.raises(ValueError, match="too early"):
        run_load(lake, "day3")
    run_load(lake, "day2")
    assert run_load(lake, "day1")["status"] == "refused"
    assert len(lake.read("gold/fact_production")) == 20


def test_defect_members(lake):
    for batch in ["day1", "day2"]:
        run_load(lake, batch)
    facts = lake.read("gold/fact_production").set_index("production_order_id")
    assert facts.loc["PO00001", "defect_key"] == -1      # Day 1: no defect data = Unknown
    assert facts.loc["PO00019", "defect_key"] == 0       # NONE = No Defect
    paint = lake.read("gold/dim_defect").set_index("defect_code").loc["PAINT", "defect_key"]
    assert facts.loc["PO00006", "defect_key"] == paint


def test_every_fact_key_exists_in_its_dimension(lake):
    for batch in ["day1", "day2", "day3"]:
        run_load(lake, batch)
    production, sales = lake.read("gold/fact_production"), lake.read("gold/fact_sales")
    for fact, names in [(production, ["date", "vehicle", "plant", "defect"]), (sales, ["date", "vehicle", "dealer"])]:
        for name in names:
            keys = lake.read(f"gold/dim_{name}")[f"{name}_key"]
            assert keys.is_unique
            assert fact[f"{name}_key"].isin(keys).all()


def test_unknown_dealer_gets_key_minus_1_and_bad_batch_still_balances(lake):
    for batch in ["day1", "day2", "day3", BAD]:
        result = run_load(lake, batch)
    assert result["balanced"]
    sale = lake.read("gold/fact_sales").set_index("invoice_id").loc["INV90007"]
    assert sale["dealer_key"] == -1


def test_reconciliation_catches_a_lost_row(lake):
    import recon
    run_load(lake, "day1")
    sales = lake.read("silver/sales_line")
    lake.write("silver/sales_line", sales.iloc[1:])       # lose one sale on purpose
    report = {r["fact"]: r for r in recon.run(lake, "day1")}
    assert report["sales"]["row_difference"] > 0
    assert report["sales"]["total_difference"] > 0


def test_cycle_time(lake):
    for batch in ["day1", "day2"]:
        run_load(lake, batch)
    hours = lake.read("gold/fact_production").set_index("production_order_id")["cycle_time_hours"]
    assert hours["PO00001"] == 55     # 1 Oct 09:00 -> 3 Oct 16:00
    assert hours["PO00006"] == 79     # updated on Day 2, same date: keeps the exact time
    assert hours["PO00019"] == 63     # only a date is known: counted to midnight
