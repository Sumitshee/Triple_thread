"""Uploads one batch folder to S3, then waits for the Lambda to finish.  (Phase 5)

python scripts/upload_batch.py data/landing/batch=day1
"""
import json
import sys
import time
from pathlib import Path

import boto3

from aws_settings import load_settings


def last_run(s3, bucket):
    try:
        return json.loads(s3.get_object(Bucket=bucket, Key="ops/last_run.json")["Body"].read())
    except s3.exceptions.NoSuchKey:
        return {}


def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        raise SystemExit("Usage: python scripts/upload_batch.py data/landing/batch=day1")
    folder = Path(sys.argv[1])
    bucket = load_settings()["bucket"]
    s3 = boto3.client("s3")
    before = last_run(s3, bucket)

    for file in sorted(folder.glob("*.csv")):
        s3.upload_file(str(file), bucket, f"landing/{folder.name}/{file.name}")
        print("uploaded", file.name)
    # The marker goes last: it says "the batch is complete" and starts the Lambda.
    s3.put_object(Bucket=bucket, Key=f"landing/{folder.name}/_SUCCESS", Body=b"")

    print("waiting for the Lambda ...")
    for _ in range(60):
        time.sleep(3)
        result = last_run(s3, bucket)
        if result != before:
            print(json.dumps(result, indent=2))
            return
    raise SystemExit("No result after 3 minutes. Look at the Lambda log and the dead-letter queue.")


if __name__ == "__main__":
    main()
