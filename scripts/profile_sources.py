"""Looks at every source file and prints row counts, empty values and key problems.  (Phase 2)

Run:  python scripts/profile_sources.py
"""
from pathlib import Path

import pandas as pd

LANDING = Path(__file__).parent.parent / "data" / "landing"
KEYS = {"vehicle_master": ["vin"], "plant_master": ["plant_code"], "dealer_master": ["dealer_code"],
        "model_catalog": ["model_code"], "calendar": ["date_key"],
        "production_orders_cdc": ["production_order_id", "vin"], "fact_production": ["production_order_id", "vin"],
        "dealer_sales": ["invoice_id", "invoice_line_no"], "fact_sales": ["invoice_id", "invoice_line_no"]}

for path in sorted(LANDING.glob("batch=*/*.csv")):
    df = pd.read_csv(path, dtype=str)
    name = path.stem.split("_day")[0]
    empty = df.isna().sum()

    print(f"\n{path.parent.name}/{path.name}")
    print(f"  rows: {len(df)}   duplicate keys: {df.duplicated(KEYS[name]).sum()}")
    print(f"  empty values: {empty[empty > 0].to_dict() or 'none'}")
    if "vin" in df:
        print(f"  bad VINs: {(~df['vin'].str.fullmatch('[A-Z0-9]{17}')).sum()}")
    for column in ["operation", "status", "currency", "primary_defect_code"]:
        if column in df:
            print(f"  {column}: {df[column].value_counts().to_dict()}")
    if "net_sales_amount" in df:
        money = df.filter(regex="gross|discount|net").astype(float)
        wrong = (money.iloc[:, 0] - money.iloc[:, 1] - money.iloc[:, 2]).abs() > 1
        print(f"  net total: {money.iloc[:, 2].sum():,.0f}   rows where net is not gross - discount: {wrong.sum()}")
