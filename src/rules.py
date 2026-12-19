"""Data quality rules. Each rule marks bad rows with a reason code.  (Phase 3)"""
import pandas as pd

OPERATIONS = ["INSERT", "UPDATE", "DELETE"]
NOT_NEGATIVE = ["gross_amount", "discount_amount", "units_produced", "actual_hours",
                "rework_hours", "defect_count"]
MUST_HAVE = {
    "sales_line": ["invoice_date", "units_sold", "gross_amount", "discount_amount", "net_sales_amount"],
    "production_order": ["units_produced"],
}
MUST_HAVE_WHEN_COMPLETED = ["completion_date", "actual_hours"]
MUST_HAVE_IN_CDC = ["change_timestamp"]
DEFECT_COLUMNS = ["rework_hours", "defect_count", "primary_defect_code", "first_pass_flag"]


def find_bad_rows(df, table, key, known_keys, build_dates, snapshot):
    """Returns one reason per row, empty when the row is good. The first broken rule wins.

    known_keys:  {key: change_timestamp} of the rows we already have in silver
    build_dates: {vin: completion_date} of the cars that are already built
    """
    reason = pd.Series(pd.NA, index=df.index, dtype="string")

    def mark(code, bad):
        reason[reason.isna() & bad.fillna(False).astype(bool)] = code

    # Rules for every row
    mark("MISSING_KEY", df[key].isna().any(axis=1))
    mark("UNKNOWN_OPERATION", ~df["operation"].isin(OPERATIONS))
    if "vin" in df:
        mark("INVALID_VIN", ~df["vin"].str.fullmatch("[A-Z0-9]{17}").fillna(False))

    if not snapshot:
        keys = key_of(df, key)
        inserted_now = keys[df["operation"] == "INSERT"]
        is_known = keys.isin(list(known_keys)) | keys.isin(inserted_now)
        mark("UNKNOWN_KEY", (df["operation"] != "INSERT") & ~is_known)
        mark("STALE_CHANGE", df["change_timestamp"] < pd.to_datetime(keys.map(known_keys)))

    # A DELETE row only needs a key. The rules below are for the other rows.
    live = df["operation"] != "DELETE"

    must_have = MUST_HAVE.get(table, [])
    if not snapshot:
        must_have = must_have + MUST_HAVE_IN_CDC
        if table == "production_order":
            must_have = must_have + DEFECT_COLUMNS
    if must_have:
        mark("BAD_VALUE", live & df[must_have].isna().any(axis=1))

    if table == "production_order":
        completed = df["status"] == "COMPLETED"
        mark("BAD_VALUE", live & ~df["status"].isin(["COMPLETED", "IN_PROGRESS"]))
        mark("BAD_VALUE", live & completed & df[MUST_HAVE_WHEN_COMPLETED].isna().any(axis=1))

    for column in NOT_NEGATIVE:
        if column in df:
            mark("NEG_AMOUNT", live & (df[column] < 0))

    if table == "sales_line":
        mark("UNSUPPORTED_CURRENCY", live & ~df["currency"].isin(["INR"]))
        net = df["gross_amount"] - df["discount_amount"]
        mark("NET_MISMATCH", live & ((net - df["net_sales_amount"]).abs() > 1))
        built_on = pd.to_datetime(df["vin"].map(build_dates))
        mark("SALE_BEFORE_BUILD", live & (df["invoice_date"] < built_on))

    return reason


def key_of(df, key):
    """Joins the key columns into one text, for example "INV00001|1"."""
    text = df[key[0]].astype("string").fillna("")
    for column in key[1:]:
        text = text + "|" + df[column].astype("string").fillna("")
    return text
