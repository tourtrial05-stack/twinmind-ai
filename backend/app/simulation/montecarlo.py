"""Monte Carlo over the digital twin.

Uncertain: price and marketing elasticity (block bootstrap), a market-wide demand
swing (ASSUMED 10%), and day-to-day sales noise.
Not covered: stockouts, supplier failures, competitors.
"""
from dataclasses import replace

import numpy as np
import pandas as pd

from ..ml.elasticity import estimate
from ..twin.scenario import Scenario, apply, project
from ..twin.state import BusinessState, marketing_elasticity


def bootstrap(df, n: int = 100, seed: int = 0):
    """Refit on resampled 14-day blocks. Prices change every 14 days."""
    rng = np.random.default_rng(seed)
    block = (df["day"] - df["day"].min()).dt.days // 14
    groups = [g for _, g in df.groupby(block)]
    price, mkt = [], []
    for _ in range(n):
        sample = pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        price.append(estimate(sample))
        mkt.append(marketing_elasticity(sample))
    return price, np.array(mkt)


def simulate(state: BusinessState, s: Scenario, draws, days: int = 30,
             runs: int = 5000, seed: int = 1, market_sd: float = 0.10) -> dict:
    """Baseline and scenario share every random number, so their difference is fair."""
    price_draws, mkt_draws = draws
    apply(state, s)  # validates the scenario
    ids = [p.id for p in state.products]
    E = np.array([[d[i] for i in ids] for d in price_draws])
    price = np.array([p.price for p in state.products])
    cost = np.array([p.unit_cost for p in state.products])
    demand = np.array([p.daily_demand for p in state.products]) * days
    f = np.array([1 + s.price_pct / 100 if s.product_id in (None, i) else 1.0 for i in ids])
    mf = 1 + s.marketing_pct / 100

    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(E), runs)
    market = rng.lognormal(-market_sd**2 / 2, market_sd, (runs, 1))
    z = rng.standard_normal((runs, len(ids)))

    def profit(mean_units, prices, marketing):
        units = np.clip(mean_units + np.sqrt(mean_units) * z, 0, None)
        return units @ (prices - cost) - marketing * days / 30

    base = profit(demand * market, price, state.monthly_marketing)
    lam = demand * market * f ** E[pick] * mf ** mkt_draws[pick, None]
    new = profit(lam, price * f, state.monthly_marketing * mf)
    low, mid, high = np.percentile(new, [5, 50, 95])
    d_low, d_mid, d_high = np.percentile(new - base, [5, 50, 95])
    return {"low": low, "median": mid, "high": high, "change_low": d_low, "change": d_mid,
            "change_high": d_high, "p_better": float((new > base).mean())}


def sensitivity(state: BusinessState, s: Scenario, factors=(0.75, 1.0, 1.25, 1.5), days: int = 30):
    """Profit change if true elasticities were `factor` times the estimates."""
    out = {}
    for k in factors:
        scaled = replace(state, products=tuple(replace(p, elasticity=p.elasticity * k)
                                               for p in state.products))
        out[k] = project(apply(scaled, s), days)["profit"] - project(scaled, days)["profit"]
    return out
