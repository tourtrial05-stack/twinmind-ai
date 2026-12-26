"""The virtual company: an immutable snapshot built from the database and trained estimates."""
import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor
from sqlalchemy import select

from .. import models as m
from ..db import ROOT
from ..ml.elasticity import CONTROLS
from ..ml.features import daily_sales


@dataclass(frozen=True)
class ProductState:
    id: int
    price: float
    unit_cost: float
    daily_demand: float
    stock: int
    elasticity: float
    min_price: float  # lowest and highest prices seen in history
    max_price: float


@dataclass(frozen=True)
class BusinessState:
    products: tuple[ProductState, ...]
    monthly_marketing: float
    marketing_elasticity: float


def marketing_elasticity(df) -> float:
    """Average effect across products. It is noisier than the price estimate."""
    cols = ["log_price", *CONTROLS]
    effects = []
    for _, g in df[~df["stocked_out"].astype(bool)].groupby("product_id"):
        model = PoissonRegressor(alpha=0, max_iter=1000).fit(g[cols] - g[cols].mean(), g["quantity"])
        effects.append(model.coef_[cols.index("log_marketing")])
    return float(np.mean(effects))


def build_state(engine, elasticity: dict[int, float] | None = None, window: int = 56) -> BusinessState:
    if elasticity is None:
        path = ROOT / "data" / "models" / "elasticity.json"
        if not path.exists():
            raise SystemExit("No trained estimates. Run: python -m app.ml.train")
        elasticity = {int(k): v for k, v in json.loads(path.read_text()).items()}
    df = daily_sales(engine)
    with engine.connect() as c:
        costs = dict(pd.read_sql(select(m.Product.id, m.Product.unit_cost), c).itertuples(index=False))
        stock = pd.read_sql(select(m.Inventory.product_id, m.Inventory.day, m.Inventory.closing_stock), c)
    stock = stock.sort_values("day").groupby("product_id")["closing_stock"].last()
    recent = df[df["day"] > df["day"].max() - pd.Timedelta(days=window)]
    products = []
    for pid, g in recent.groupby("product_id"):
        history = df[df["product_id"] == pid]
        normal = g[~g["stocked_out"].astype(bool) & (g["promo"] == 0)]
        if normal.empty:
            raise ValueError(f"Product {pid} has no recent normal sales days")
        price = float(normal["price"].iloc[-1])
        e = elasticity[int(pid)]
        # Restate each recent day's sales as if it had been sold at today's price.
        demand = float((normal["quantity"] * (price / normal["price"]) ** e).mean())
        products.append(ProductState(int(pid), price, float(costs[pid]), demand, int(stock[pid]), e,
                                     float(history["price"].min()), float(history["price"].max())))
    latest = df[df["day"] == df["day"].max()]["marketing"].iloc[0]
    return BusinessState(tuple(products), float(latest), marketing_elasticity(df))
