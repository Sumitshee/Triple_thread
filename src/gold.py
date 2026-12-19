"""Gold: the star schema, 5 dimensions and 2 facts. Fully rebuilt from silver every time.  (Phase 4)"""
import hashlib

import pandas as pd

UNKNOWN = -1     # the code is missing, or is not in the master data
NO_DEFECT = 0    # the car was inspected and has no defect


def run(lake):
    orders = lake.read("silver/production_order")
    orders = orders[(orders["status"] == "COMPLETED") & ~orders["is_deleted"]]
    sales = lake.read("silver/sales_line")
    sales = sales[~sales["is_deleted"]]

    dim_vehicle = build_dim_vehicle(lake)
    dim_plant = build_dim(lake, "plant", "plant_key", "plant_code")
    dim_dealer = build_dim(lake, "dealer", "dealer_key", "dealer_code")
    dim_defect = build_dim_defect(orders)

    fact_production = pd.DataFrame({
        "date_key": date_key(orders["completion_date"]),
        "vehicle_key": look_up(orders["vin"], dim_vehicle, "vin", "vehicle_key"),
        "plant_key": look_up(orders["plant_code"], dim_plant, "plant_code", "plant_key"),
        "defect_key": look_up(orders["primary_defect_code"], dim_defect, "defect_code", "defect_key"),
        "production_order_id": orders["production_order_id"],
        "units_produced": orders["units_produced"],
        "standard_hours": orders["standard_hours"],
        "actual_hours": orders["actual_hours"],
        "rework_hours": orders["rework_hours"],
        "defect_count": orders["defect_count"],
        "first_pass_flag": orders["first_pass_flag"],
        "cycle_time_hours": cycle_time_hours(orders),
        "completion_date": orders["completion_date"],
        "change_timestamp": orders["change_timestamp"],
        "batch_id": orders["batch_id"],
        "year_month": orders["completion_date"].dt.strftime("%Y-%m").astype("string"),
    })

    fact_sales = pd.DataFrame({
        "date_key": date_key(sales["invoice_date"]),
        "vehicle_key": look_up(sales["vin"], dim_vehicle, "vin", "vehicle_key"),
        "dealer_key": look_up(sales["dealer_code"], dim_dealer, "dealer_code", "dealer_key"),
        "invoice_id": sales["invoice_id"],
        "invoice_line_no": sales["invoice_line_no"],
        "units_sold": sales["units_sold"],
        "gross_amount": sales["gross_amount"],
        "discount_amount": sales["discount_amount"],
        "net_sales_amount": sales["net_sales_amount"],
        "currency": sales["currency"],
        "invoice_date": sales["invoice_date"],
        "change_timestamp": sales["change_timestamp"],
        "batch_id": sales["batch_id"],
        "year_month": sales["invoice_date"].dt.strftime("%Y-%m").astype("string"),
    })

    calendar = lake.read("silver/calendar")
    lake.write("gold/dim_date", calendar[["date_key", "full_date", "day", "month", "quarter",
                                          "year", "week", "day_name"]])
    lake.write("gold/dim_vehicle", dim_vehicle)
    lake.write("gold/dim_plant", dim_plant)
    lake.write("gold/dim_dealer", dim_dealer)
    lake.write("gold/dim_defect", dim_defect)
    lake.write("gold/fact_production", fact_production, partition="year_month")
    lake.write("gold/fact_sales", fact_sales, partition="year_month")


def make_key(code):
    """The same code always gives the same number, so keys never change when gold is rebuilt."""
    return int(hashlib.md5(code.encode()).hexdigest()[:15], 16)


def look_up(codes, dim, code_column, key_column):
    """Business code -> surrogate key. A code that is not in the dimension gets -1."""
    keys = dict(zip(dim[code_column], dim[key_column]))
    return codes.fillna("").map(lambda code: keys.get(code, UNKNOWN)).astype("int64")


def date_key(dates):
    """2026-10-03 -> 20261003"""
    return dates.dt.strftime("%Y%m%d").astype("int64")


def cycle_time_hours(orders):
    """Hours from the actual start to the actual completion.

    Day 1 has the exact completion time. Day 2/3 only send the date, so for a new date
    we count until midnight at the start of that day. The result is then an estimate.
    """
    same_day = orders["actual_completion"].dt.normalize() == orders["completion_date"]
    finished = orders["actual_completion"].where(same_day, orders["completion_date"])
    return (finished - orders["actual_start"]).dt.total_seconds() / 3600


def build_dim(lake, table, key_column, code_column):
    """A silver master table + a surrogate key + the Unknown member."""
    df = lake.read(f"silver/{table}")
    df = df.drop(columns=["operation", "change_timestamp", "is_deleted",
                          "batch_id", "source_file", "source_row", "ingested_at"])
    return add_keys(df, key_column, code_column)


def build_dim_vehicle(lake):
    vehicle = build_dim(lake, "vehicle", "vehicle_key", "vin")
    model = lake.read("silver/model")[["model_code", "model_name", "body_type"]]
    df = vehicle.merge(model, on="model_code", how="left")
    df[["model_name", "body_type"]] = df[["model_name", "body_type"]].fillna("Unknown")
    return df


def build_dim_defect(orders):
    """There is no defect master, so we use the codes that the production rows contain."""
    codes = sorted(set(orders["primary_defect_code"].dropna()) - {"NONE"})
    rows = [
        (UNKNOWN, "UNKNOWN", "Unknown", "Not inspected, or no defect data received"),
        (NO_DEFECT, "NONE", "No Defect", "Inspected, no defect found"),
    ]
    rows += [(make_key(c), c, c.title(), f"{c.title()} defect") for c in codes]
    df = pd.DataFrame(rows, columns=["defect_key", "defect_code", "defect_category", "defect_description"])
    df["severity"] = "Not provided"           # the company has not given us a severity
    return df.astype({c: "string" for c in df.columns if c != "defect_key"})


def add_keys(df, key_column, code_column):
    """Puts the surrogate key first and adds one Unknown row (key -1)."""
    df = df.copy()
    df.insert(0, key_column, df[code_column].map(make_key).astype("int64"))
    unknown = {c: "Unknown" if df[c].dtype == "string" else pd.NA for c in df.columns}
    unknown[key_column] = UNKNOWN
    unknown[code_column] = "UNKNOWN"
    return pd.concat([df, pd.DataFrame([unknown]).astype(df.dtypes)], ignore_index=True)
