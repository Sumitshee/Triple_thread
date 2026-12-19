"""Runs the real AWS code against moto, a fake AWS in memory. No account is needed."""
import json

import boto3
import moto
import pandas as pd
import pytest

from conftest import ROOT
from lake import S3Lake
from handler import handler, run_load

BUCKET, DATABASE = "test-lake", "abc_motors"


@pytest.fixture
def aws(monkeypatch):
    for name, value in {"AWS_DEFAULT_REGION": "us-east-1", "AWS_ACCESS_KEY_ID": "testing",
                        "AWS_SECRET_ACCESS_KEY": "testing", "LAKE_BUCKET": BUCKET,
                        "GLUE_DATABASE": DATABASE}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    with moto.mock_aws():
        boto3.client("s3").create_bucket(Bucket=BUCKET)
        boto3.client("glue").create_database(DatabaseInput={"Name": DATABASE})
        yield


def upload(folder):
    """Uploads a batch and calls the Lambda with the same event that S3 and SQS send."""
    for file in folder.glob("*.csv"):
        boto3.client("s3").upload_file(str(file), BUCKET, f"landing/{folder.name}/{file.name}")
    key = f"landing/{folder.name}/_SUCCESS".replace("=", "%3D")      # S3 sends "=" as %3D
    body = json.dumps({"Records": [{"s3": {"object": {"key": key}}}]})
    handler({"Records": [{"body": body}]}, None)


def test_aws_gives_the_same_gold_as_the_laptop(aws, lake):
    for day in ["day1", "day2", "day3"]:
        upload(ROOT / "data" / "landing" / f"batch={day}")
        run_load(lake, day)
    upload(ROOT / "data" / "landing" / "batch=day3")                 # replay

    s3_lake = S3Lake(BUCKET, DATABASE)
    for table in ["dim_date", "dim_vehicle", "dim_plant", "dim_dealer", "dim_defect",
                  "fact_production", "fact_sales", "recon_report"]:
        a, b = lake.read(f"gold/{table}"), s3_lake.read(f"gold/{table}")
        sort = list(a.columns[:5])
        a, b = (df.sort_values(sort, ignore_index=True)[a.columns] for df in (a, b))
        pd.testing.assert_frame_equal(a, b, check_dtype=False)

    tables = {t["Name"] for t in boto3.client("glue").get_tables(DatabaseName=DATABASE)["TableList"]}
    assert sorted(t for t in tables if t.startswith(("dim_", "fact_"))) == [
        "dim_date", "dim_dealer", "dim_defect", "dim_plant", "dim_vehicle", "fact_production", "fact_sales"]


def test_poison_batch_fails_and_changes_nothing(aws):
    for day in ["day1", "day2", "day3"]:
        upload(ROOT / "data" / "landing" / f"batch={day}")
    s3_lake = S3Lake(BUCKET, DATABASE)
    before = s3_lake.read("silver/production_order")
    with pytest.raises(ValueError, match="vin"):                     # SQS then retries, then the DLQ
        upload(ROOT / "poison_test" / "batch=day4_poison_test")
    pd.testing.assert_frame_equal(before, s3_lake.read("silver/production_order"))
    assert s3_lake.read_json("ops/state.json")["last_number"] == 3


def test_s3_test_message_is_ignored(aws):
    handler({"Records": [{"body": json.dumps({"Event": "s3:TestEvent"})}]}, None)
