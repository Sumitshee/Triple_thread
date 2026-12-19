"""The entry point. Runs bronze -> silver -> gold -> reconciliation for one batch.  (Phases 4 and 5)"""
import json
import os
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import bronze
import gold
import recon
import silver

STATE = "ops/state.json"         # the last batch that finished (the watermark)
LAST_RUN = "ops/last_run.json"   # the result of the last run, read by upload_batch.py


def run_load(lake, batch):
    """Loads one batch. Running the same batch again is safe. An older batch is refused."""
    number = recon.batch_number(batch)
    last = lake.read_json(STATE).get("last_number", 0)

    if number < last:
        return finish(lake, batch, "refused", reason=f"day{last} is already loaded")
    if number > last + 1:
        raise ValueError(f"{batch} arrived too early: the last loaded batch is day{last}")

    bronze_rows = bronze.run(lake, batch)
    counts = silver.run(lake, batch, bronze_rows, bronze.is_snapshot(bronze_rows))
    gold.run(lake)
    report = recon.run(lake, batch)

    lake.write_json(STATE, {"last_number": number, "last_batch": batch})
    balanced = all(r["row_difference"] == 0 and r["total_difference"] == 0 for r in report)
    return finish(lake, batch, "loaded", balanced=balanced, counts=counts, reconciliation=report)


def finish(lake, batch, status, **details):
    """Logs one JSON line (it goes to CloudWatch on AWS) and saves it in the lake."""
    result = {"batch": batch, "status": status, "finished_at": datetime.now(timezone.utc).isoformat(), **details}
    print(json.dumps(result))
    lake.write_json(LAST_RUN, result)
    return result


def handler(event, context):
    """Called by AWS Lambda. Each SQS message holds an S3 event for one _SUCCESS file."""
    from lake import S3Lake
    lake = S3Lake(os.environ["LAKE_BUCKET"], os.environ["GLUE_DATABASE"])

    for message in event["Records"]:
        s3_event = json.loads(message["body"])
        for record in s3_event.get("Records", []):           # S3's own test message has no Records
            path = unquote_plus(record["s3"]["object"]["key"])  # landing/batch=day1/_SUCCESS
            run_load(lake, path.split("/")[1].removeprefix("batch="))
