"""Empties the lake before a clean demo: deletes ALL files in our bucket and all our Glue tables.

python scripts/reset_lake.py --yes
"""
import sys

import awswrangler as wr
import boto3

from aws_settings import load_settings


def main():
    settings = load_settings()
    if "--yes" not in sys.argv:
        raise SystemExit(f"This deletes everything in {settings['bucket']}. Add --yes to do it.")
    boto3.resource("s3").Bucket(settings["bucket"]).objects.all().delete()
    for table in list(wr.catalog.get_tables(database=settings["database"])):
        wr.catalog.delete_table_if_exists(database=settings["database"], table=table["Name"])
    print("The lake is empty.")


if __name__ == "__main__":
    main()
