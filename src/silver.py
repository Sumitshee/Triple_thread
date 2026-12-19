"""Silver: clean, check and merge the bronze rows into typed tables.  (Phase 3)"""
import pandas as pd

from column_map import (AUDIT, CARRY_OVER, CDC, CODES, DATES, DECIMALS, FILES, NOT_IN_FILE, TABLES,
                        WHOLE_NUMBERS)
from rules import find_bad_rows, key_of

TEXT = "string"


def run(lake, batch, bronze_rows, snapshot):
    """Loads every file of the batch into silver. Returns the counts per file."""
    counts, rejected = [], []

    # 1. Clean every file first. A missing column stops the batch here, before anything is written.
    # The loop follows the order in column_map: production before sales.
    cleaned = {source: clean(bronze_rows[source], source) for source in FILES if source in bronze_rows}

    for source, new in cleaned.items():
        table = FILES[source]["table"]
        key = TABLES[table]["key"]
        raw = bronze_rows[source]
        old = pd.DataFrame() if snapshot else lake.read(f"silver/{table}")

        # 2. Reject bad rows, with a reason
        known_keys = {} if old.empty else dict(zip(key_of(old, key), old["change_timestamp"]))
        build_dates = get_build_dates(lake) if table == "sales_line" else {}
        reason = find_bad_rows(new, table, key, known_keys, build_dates, snapshot)

        # 3. The same key twice in one batch: keep the newest change
        good = new[reason.isna()].sort_values("change_timestamp", kind="stable")
        repeated = good.index[good.duplicated(key, keep="last")]
        reason[repeated] = "DUPLICATE_ROW"
        good = good.drop(repeated)

        # 4. Merge into the rows we already have
        lake.write(f"silver/{table}", merge(old, good, table))

        rejected.append(quarantine_rows(raw, reason, source))
        counts.append(count_rows(batch, source, raw, good, reason))

    replace_batch(lake, "silver/quarantine", batch, pd.concat(rejected))
    replace_batch(lake, "silver/cdc_log", batch, pd.DataFrame(counts))
    return counts


def clean(raw, source):
    """Standard column names, trimmed text, uppercase codes, real dates and numbers."""
    table = FILES[source]["table"]
    df = raw.rename(columns=FILES[source]["rename"])
    columns = TABLES[table]["columns"]

    missing = [c for c in columns if c not in df and c not in NOT_IN_FILE.get(source, [])]
    if missing:
        raise ValueError(f"{source}: required columns are missing: {missing}")

    df = df.reindex(columns=columns + CDC + AUDIT)
    if source == "fact_production":
        df["status"] = "COMPLETED"            # this file only holds completed orders
    if source not in ("fact_production", "fact_sales"):
        df["operation"] = "INSERT"            # Day 1 has no operation column: every row is new

    df = set_types(df)
    if source == "production_orders_cdc":
        df["completion_date"] = df["actual_completion"].dt.normalize()  # drop the time part
    df["is_deleted"] = df["operation"] == "DELETE"
    return df


def set_types(df):
    """Gives each column its type. A value that cannot be converted becomes empty."""
    for column in df.columns:
        if column in DATES:
            df[column] = pd.to_datetime(df[column], errors="coerce", format="ISO8601").astype("datetime64[ns]")
        elif column in DECIMALS:
            df[column] = pd.to_numeric(df[column], errors="coerce").astype("float64")
        elif column in WHOLE_NUMBERS:
            number = pd.to_numeric(df[column], errors="coerce")
            df[column] = number.where(number % 1 == 0).astype("Int64")
        elif column not in ("is_deleted", "source_row"):
            text = df[column].astype(TEXT).str.strip().replace("", pd.NA)
            if column in CODES:
                text = text.str.upper().str.replace(" ", "_")
            df[column] = text
    return df


def merge(old, new, table):
    """Upsert: a new row replaces the old row with the same key. Others stay.

    A DELETE is also just a row that replaces the old one, with is_deleted = True (soft delete).
    Running the same batch again gives the same result.
    """
    key = TABLES[table]["key"]
    if not old.empty:
        if table == "production_order":
            new = new.copy()
            old_by_key = old.set_index(key_of(old, key))
            for column in CARRY_OVER:
                new[column] = new[column].fillna(key_of(new, key).map(old_by_key[column]))
        untouched = old[~key_of(old, key).isin(key_of(new, key))]
        new = pd.concat([untouched, new]) if len(untouched) else new
    return set_types(new[TABLES[table]["columns"] + CDC + AUDIT]).sort_values(key, ignore_index=True)


def get_build_dates(lake):
    """{vin: completion date} for every car that is built and not deleted."""
    orders = lake.read("silver/production_order")
    built = orders[(orders["status"] == "COMPLETED") & ~orders["is_deleted"]]
    return dict(zip(built["vin"], built["completion_date"]))


def quarantine_rows(raw, reason, source):
    """The rejected rows exactly as they arrived, with the reason."""
    bad = raw[reason.notna()]
    return pd.DataFrame({
        "source": source,
        "batch_id": bad["batch_id"],
        "source_file": bad["source_file"],
        "source_row": bad["source_row"],
        "error_reason": reason[reason.notna()],
        "raw_row": [row.to_json() for _, row in bad.drop(columns=AUDIT).iterrows()],
        "ingested_at": bad["ingested_at"],
    }).astype({"source": TEXT, "batch_id": TEXT, "source_file": TEXT, "raw_row": TEXT})


def count_rows(batch, source, raw, good, reason):
    """One audit line per file. received = inserted + updated + deleted + quarantined + duplicates"""
    duplicates = int((reason == "DUPLICATE_ROW").sum())
    return {
        "batch_id": batch,
        "source": source,
        "received": len(raw),
        "inserted": int((good["operation"] == "INSERT").sum()),
        "updated": int((good["operation"] == "UPDATE").sum()),
        "deleted": int((good["operation"] == "DELETE").sum()),
        "quarantined": int(reason.notna().sum()) - duplicates,
        "duplicates": duplicates,
    }


def replace_batch(lake, table, batch, rows):
    """Replaces this batch's lines in a log table, so a rerun never adds them twice."""
    old = lake.read(table)
    if not old.empty:
        others = old[old["batch_id"] != batch]
        rows = pd.concat([others, rows]) if len(others) and len(rows) else (others if len(others) else rows)
    lake.write(table, rows.reset_index(drop=True))
