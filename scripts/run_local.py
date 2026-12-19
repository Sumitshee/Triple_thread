"""Runs the whole pipeline on this laptop and prints the results. No AWS needed.

python scripts/run_local.py              Day 1, 2 and 3, then all KPI and reconciliation views
python scripts/run_local.py --bad-rows   the same, plus our test batch of bad rows
"""
import argparse
import shutil
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from handler import run_load  # noqa: E402
from lake import LocalLake  # noqa: E402


def open_views(lake_folder):
    """Opens the parquet tables in DuckDB, then creates the same views we create in Athena."""
    db = duckdb.connect()
    for folder in sorted(lake_folder.glob("silver/*")) + sorted(lake_folder.glob("gold/*")):
        name = folder.name if folder.parent.name == "gold" else f"silver_{folder.name}"
        db.execute(f"CREATE VIEW {name} AS SELECT * FROM "
                   f"read_parquet('{folder.as_posix()}/**/*.parquet', hive_partitioning = true)")
    views = []
    for file in sorted((ROOT / "sql").glob("*.sql")):
        db.execute(file.read_text(encoding="utf-8"))
        views.append(file.stem)
    return db, views


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bad-rows", action="store_true")
    args = parser.parse_args()

    lake_folder = ROOT / "lake"
    shutil.rmtree(lake_folder, ignore_errors=True)        # always start from an empty lake
    shutil.copytree(ROOT / "data" / "landing", lake_folder / "landing")
    batches = ["day1", "day2", "day3"]
    if args.bad_rows:
        shutil.copytree(ROOT / "bad_rows_test", lake_folder / "landing", dirs_exist_ok=True)
        batches.append("day4_bad_rows_test")

    for batch in batches:
        run_load(LocalLake(lake_folder), batch)

    db, views = open_views(lake_folder)
    for view in views:
        print(f"\n=== {view}")
        print(db.execute(f"SELECT * FROM {view} ORDER BY ALL").df().to_string(index=False))
    if args.bad_rows:
        print("\n=== quarantine")
        print(db.execute("SELECT source_file, source_row, error_reason FROM silver_quarantine").df().to_string(index=False))


if __name__ == "__main__":
    main()
