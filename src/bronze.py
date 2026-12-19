"""Bronze: an exact copy of every file, plus four audit columns.  (Phase 3)"""
import re

import pandas as pd

from column_map import CDC_FILES, SNAPSHOT_FILES


def run(lake, batch):
    """Copies landing/batch=<batch>/*.csv to bronze. Returns {file name: rows}."""
    rows = {}
    for path in lake.list_csv(f"landing/batch={batch}"):
        file_name = re.split(r"[/\\]", path)[-1]
        source = re.sub(r"(_day\d+_incremental)?\.csv$", "", file_name)  # fact_sales_day2_... -> fact_sales

        df = lake.read_csv(path)
        df = df.rename(columns={"batch_id": "source_batch_id"})  # the file's own batch_id, kept as it came
        df["batch_id"] = batch
        df["source_file"] = file_name
        df["source_row"] = range(2, len(df) + 2)                 # line number in the CSV (line 1 = header)
        df["ingested_at"] = pd.Timestamp.now("UTC").tz_localize(None)
        rows[source] = df

    # Check BEFORE writing: a batch must be a full Day 1 snapshot or a full set of change files.
    if set(rows) not in (set(SNAPSHOT_FILES), set(CDC_FILES)):
        raise ValueError(f"{batch}: unexpected set of files {sorted(rows)}")

    for source, df in rows.items():
        lake.write(f"bronze/{source}", df, partition="batch_id", keep_other_partitions=True)
    return rows


def is_snapshot(rows):
    return set(rows) == set(SNAPSHOT_FILES)
