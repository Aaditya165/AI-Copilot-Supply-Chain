import pandas as pd
import numpy as np
from typing import Dict, Any


def _find_column(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None

def load_dataset(file_path_or_buffer) -> pd.DataFrame:
    #load CSV and normalize column names.
    df = pd.read_csv(file_path_or_buffer)
    #strip column whitespace
    df.columns = [c.strip() for c in df.columns]
    return df

def parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    #try to find common date columns and parse them
    for col in df.columns:
        if any(x.lower() in col.lower() for x in ["date", "Date", "date"]):
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce')
            except Exception:
                df[col] = pd.to_datetime(df[col], infer_datetime_format=True, errors='coerce')
    return df

def compute_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    here it adds derived columns:
    - processing_time_days: Dispatch_Date - Order_Date (fallback Delivery - Order)
    - shipping_delay_days: Delay_Days if present else Delivery_Date - Dispatch_Date
    - is_delayed: boolean (shipping_delay_days > 3)
    """
    df = df.copy()
    df = parse_dates(df)

    # Choose a common name for order, dispatch/ship, delivery columns
    order_col = _find_column(df, ["Order_Date", "Order Date", "order_date"])
    dispatch_col = _find_column(df, ["Dispatch_Date", "Ship_Date", "dispatch_date", "ship_date"])
    delivery_col = _find_column(df, ["Delivery_Date", "Delivery Date", "delivery_date"])
    delay_col = _find_column(df, ["Delay_Days", "Delay Days", "delay_days", "DelayDays"])

    # processing_time_days
    if order_col and dispatch_col and pd.api.types.is_datetime64_any_dtype(df[order_col]) and pd.api.types.is_datetime64_any_dtype(df[dispatch_col]):
        df["processing_time_days"] = (df[dispatch_col] - df[order_col]).dt.days
    elif order_col and delivery_col and pd.api.types.is_datetime64_any_dtype(df[order_col]) and pd.api.types.is_datetime64_any_dtype(df[delivery_col]):
        df["processing_time_days"] = (df[delivery_col] - df[order_col]).dt.days
    else:
        df["processing_time_days"] = np.nan

    # shipping_delay_days
    if delay_col and pd.api.types.is_numeric_dtype(df[delay_col]):
        df["shipping_delay_days"] = pd.to_numeric(df[delay_col], errors='coerce')
    elif delivery_col and dispatch_col and pd.api.types.is_datetime64_any_dtype(df[delivery_col]) and pd.api.types.is_datetime64_any_dtype(df[dispatch_col]):
        df["shipping_delay_days"] = (df[delivery_col] - df[dispatch_col]).dt.days
    else:
        df["shipping_delay_days"] = np.nan

    # If any negative or weird values, keep but note they exist
    df["is_delayed"] = df["shipping_delay_days"].apply(lambda x: bool(x > 3) if pd.notnull(x) else False)

    # Some normalization for warehouse/product columns (try multiple possible names)
    for colname in ["Warehouse", "warehouse", "Warehouse_ID", "warehouse_id"]:
        if colname in df.columns:
            df.rename(columns={colname: "Warehouse"}, inplace=True)
            break

    for colname in ["Product", "product", "Product_Category", "product_category"]:
        if colname in df.columns:
            df.rename(columns={colname: "Product"}, inplace=True)
            break

    return df


def generate_summary(df, top_n=10):
    import pandas as pd
    import numpy as np

    df = df.copy()

    total_orders = len(df)

    avg_delay = None
    if "shipping_delay_days" in df.columns:
        avg_delay = df["shipping_delay_days"].mean()

    delayed_pct = None
    if "is_delayed" in df.columns:
        delayed_pct = (df["is_delayed"].sum() / total_orders) * 100

    # AUTOMATIC COLUMN ANALYSIS
    categorical_metrics = {}
    for col in df.columns:
        # skip obvious numeric or date columns
        if pd.api.types.is_numeric_dtype(df[col]):
            continue

        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue

        # skip high cardinality columns like Order_ID
        if df[col].nunique() > 25:
            continue

        if col == "Order_ID":
            continue

        try:
            grouped = df.groupby(col).agg(
                avg_delay=("shipping_delay_days", "mean"),
                order_count=("Order_ID", "count")
            ).fillna(0)
            
            grouped = grouped.sort_values("avg_delay", ascending=False)

            metrics = {}

            for idx, row in grouped.iterrows():
                metrics[str(idx)] = {
                    "avg_delay": round(float(row["avg_delay"]), 2),
                    "order_count": int(row["order_count"])
                }

            categorical_metrics[col] = metrics

        except Exception:
            continue

    summary = {
        "total_orders": int(total_orders),
        "average_delay_days": None if avg_delay is None else round(float(avg_delay), 2),
        "delayed_order_percentage": None if delayed_pct is None else round(float(delayed_pct), 2),
        "categorical_metrics": categorical_metrics
    }

    return summary