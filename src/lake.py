"""Reads and writes the data lake. The lake is a local folder OR an S3 bucket.

All other files use only this class, so the same pipeline runs on a laptop and on AWS.
A table name is its path in the lake, for example "silver/vehicle".
"""
import json
import shutil
from pathlib import Path

import pandas as pd


class LocalLake:
    """A normal folder on this laptop. Used for development and tests."""

    def __init__(self, root):
        self.root = Path(root)

    def list_csv(self, folder):
        return sorted(str(p) for p in (self.root / folder).glob("*.csv"))

    def read_csv(self, path):
        return pd.read_csv(path, dtype=str, keep_default_na=False)

    def read(self, table):
        folder = self.root / table
        return plain_text(pd.read_parquet(folder)) if folder.exists() else pd.DataFrame()

    def write(self, table, df, partition=None, keep_other_partitions=False):
        """Replaces the table. With keep_other_partitions, replaces only the partitions in df."""
        folder = self.root / table
        if keep_other_partitions:
            for value in df[partition].unique():
                shutil.rmtree(folder / f"{partition}={value}", ignore_errors=True)
        else:
            shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True, exist_ok=True)
        if partition:
            df.to_parquet(folder, index=False, partition_cols=[partition])
        else:
            df.to_parquet(folder / "data.parquet", index=False)

    def read_json(self, path):
        file = self.root / path
        return json.loads(file.read_text()) if file.exists() else {}

    def write_json(self, path, data):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(data))


class S3Lake:
    """An S3 bucket. Every table is also registered in Glue, so Athena can query it."""

    def __init__(self, bucket, database):
        import awswrangler
        import boto3
        self.wr = awswrangler
        self.s3 = boto3.client("s3")
        self.bucket = bucket
        self.database = database

    def list_csv(self, folder):
        return sorted(self.wr.s3.list_objects(f"s3://{self.bucket}/{folder}/", suffix=".csv"))

    def read_csv(self, path):
        return self.wr.s3.read_csv(path, dtype=str, keep_default_na=False)

    def read(self, table):
        try:
            return plain_text(self.wr.s3.read_parquet(f"s3://{self.bucket}/{table}/", dataset=True))
        except self.wr.exceptions.NoFilesFound:
            return pd.DataFrame()

    def write(self, table, df, partition=None, keep_other_partitions=False):
        layer, name = table.split("/")
        self.wr.s3.to_parquet(
            df, path=f"s3://{self.bucket}/{table}/", dataset=True, index=False,
            partition_cols=[partition] if partition else None,
            mode="overwrite_partitions" if keep_other_partitions else "overwrite",
            database=self.database,
            table=name if layer == "gold" else f"{layer}_{name}",  # fact_sales, silver_vehicle, ...
        )

    def read_json(self, path):
        try:
            return json.loads(self.s3.get_object(Bucket=self.bucket, Key=path)["Body"].read())
        except self.s3.exceptions.NoSuchKey:
            return {}

    def write_json(self, path, data):
        self.s3.put_object(Bucket=self.bucket, Key=path, Body=json.dumps(data))


def plain_text(df):
    """Partition columns come back as 'category'. Turn them into normal text."""
    for column in df.select_dtypes("category"):
        df[column] = df[column].astype("string")
    return df
