"""Creates all views in Athena, prints them, and shows what partitions save.  (Phases 5 and 6)

python scripts/run_athena.py
"""
import awswrangler as wr

from aws_settings import ROOT, load_settings


def main():
    settings = load_settings()
    where = {"database": settings["database"], "workgroup": settings["workgroup"]}

    for file in sorted((ROOT / "sql").glob("*.sql")):
        wr.athena.start_query_execution(sql=file.read_text(encoding="utf-8"), wait=True, **where)
        rows = wr.athena.read_sql_query(f"SELECT * FROM {file.stem}", ctas_approach=False, **where)
        print(f"\n=== {file.stem}\n{rows.to_string(index=False)}")

    print("\n=== Bytes scanned: one month against all months")
    for name, condition in [("October only", "WHERE year_month = '2026-10'"), ("all months", "")]:
        query = f"SELECT SUM(net_sales_amount) FROM fact_sales {condition}"
        done = wr.athena.start_query_execution(sql=query, wait=True, **where)
        print(f"{name}: {done['Statistics']['DataScannedInBytes']} bytes")


if __name__ == "__main__":
    main()
