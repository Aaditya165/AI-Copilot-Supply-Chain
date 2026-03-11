import plotly.express as px
import pandas as pd

def delay_per_warehouse_chart(df: pd.DataFrame):
    if "Warehouse" not in df.columns:
        return None
    agg = df.groupby("Warehouse")["shipping_delay_days"].mean().reset_index().sort_values("shipping_delay_days", ascending=False)
    fig = px.bar(agg, x="Warehouse", y="shipping_delay_days", labels={"shipping_delay_days":"avg delay (days)"}, title="Average shipping delay per warehouse")
    return fig

def delayed_orders_chart(df: pd.DataFrame):
    if "Warehouse" not in df.columns:
        return None
    agg = df.groupby("Warehouse")["is_delayed"].sum().reset_index().sort_values("is_delayed", ascending=False)
    fig = px.bar(agg, x="Warehouse", y="is_delayed", labels={"is_delayed":"delayed orders"}, title="Number of delayed orders per warehouse")
    return fig

def shipping_delay_distribution(df: pd.DataFrame):
    if "shipping_delay_days" not in df.columns:
        return None
    fig = px.histogram(df, x="shipping_delay_days", nbins=30, title="Shipping delay distribution (days)", labels={"shipping_delay_days":"delay (days)"})
    return fig

