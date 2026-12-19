"""Runs every SQL view on the real data and checks the KPI numbers."""
import pytest

from conftest import ROOT
from handler import run_load


@pytest.fixture
def db(lake):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from run_local import open_views
    for batch in ["day1", "day2", "day3"]:
        run_load(lake, batch)
    return open_views(lake.root)[0]


def one(db, sql):
    return db.execute(sql).fetchone()[0]


def test_kpi_numbers(db):
    # Worked out by hand from the CSV files
    assert one(db, "SELECT SUM(units_produced) FROM kpi_01_production_volume") == 19
    assert one(db, "SELECT SUM(inspected_cars) FROM kpi_03_first_pass_yield") == 4
    assert one(db, "SELECT SUM(passed_first_time) FROM kpi_03_first_pass_yield") == 1
    assert one(db, "SELECT SUM(defects) FROM kpi_04_defects_per_100") == 5
    assert one(db, "SELECT SUM(rework_hours) FROM kpi_05_rework_per_vehicle") == 7.5
    assert one(db, "SELECT SUM(units_sold) FROM kpi_06_vehicles_sold") == 15
    net = 18478500 + (1358000 + 1600500 - 5000 - 1056000) + (1824000 + 1421000 - 10000 - 1552000)
    assert one(db, "SELECT SUM(net_revenue) FROM kpi_07_net_revenue") == net
    assert one(db, "SELECT COUNT(*) FROM kpi_10_lead_time") == 15
    assert one(db, "SELECT lead_time_days FROM kpi_10_lead_time WHERE vin = 'SYNTHCAR000000001'") == 6
    assert one(db, "SELECT COUNT(*) FROM kpi_11_inventory_aging") == 4


def test_reconciliation_views_show_zero_difference(db):
    assert one(db, "SELECT SUM(ABS(difference)) FROM recon_cdc") == 0
    assert one(db, "SELECT SUM(row_difference + total_difference) FROM recon_production") == 0
    assert one(db, "SELECT SUM(row_difference + total_difference) FROM recon_sales") == 0
    assert one(db, "SELECT SUM(ABS(difference)) FROM recon_sales_by_date") == 0
