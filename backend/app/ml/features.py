import numpy as np
import pandas as pd
from sqlalchemy import select

from .. import models as m


def daily_sales(engine) -> pd.DataFrame:
    """One row per product per day, including days with zero sales."""
    with engine.connect() as c:
        inv = pd.read_sql(select(m.Inventory.product_id, m.Inventory.day, m.Inventory.price,
                                 m.Inventory.on_promo, m.Inventory.stocked_out), c)
        sales = pd.read_sql(
            select(m.Transaction.product_id, m.Order.order_date.label("day"), m.Transaction.quantity)
            .join(m.Order, m.Order.id == m.Transaction.order_id), c)
        mkt = pd.read_sql(select(m.MarketingCampaign.month, m.MarketingCampaign.spend), c)
    units = sales.groupby(["product_id", "day"], as_index=False)["quantity"].sum()
    df = inv.merge(units, on=["product_id", "day"], how="left").fillna({"quantity": 0})
    df["day"] = pd.to_datetime(df["day"])
    mkt["month"] = pd.to_datetime(mkt["month"])
    monthly = mkt.groupby("month")["spend"].sum().astype(float)
    df["marketing"] = df["day"].dt.to_period("M").dt.to_timestamp().map(monthly)
    df["price"] = df["price"].astype(float)
    angle = 2 * np.pi * df["day"].dt.day_of_year / 365
    df["sin1"], df["cos1"] = np.sin(angle), np.cos(angle)
    df["sin2"], df["cos2"] = np.sin(2 * angle), np.cos(2 * angle)
    df["weekend"] = (df["day"].dt.day_of_week >= 5).astype(int)
    df["promo"] = df["on_promo"].astype(int)
    df["log_price"] = np.log(df["price"])
    df["log_marketing"] = np.log(df["marketing"])
    df = df.sort_values(["product_id", "day"]).reset_index(drop=True)
    past = df.groupby("product_id")["quantity"]
    # Lags use only earlier days, so the model never sees the day it is predicting.
    df["lag7"] = past.shift(7)
    df["avg28"] = past.transform(lambda x: x.shift(1).rolling(28).mean())
    return df
