"""Deterministic what-if rules. The original state is never modified."""
from dataclasses import dataclass, replace

from .state import BusinessState


@dataclass(frozen=True)
class Scenario:
    price_pct: float = 0.0
    marketing_pct: float = 0.0
    product_id: int | None = None  # None means every product


def apply(state: BusinessState, s: Scenario) -> BusinessState:
    if s.price_pct <= -100 or s.marketing_pct <= -100:
        raise ValueError("A change must be greater than -100%")
    if s.product_id is not None and s.product_id not in {p.id for p in state.products}:
        raise ValueError(f"Unknown product {s.product_id}")
    price_f, mkt_f = 1 + s.price_pct / 100, 1 + s.marketing_pct / 100
    lift = mkt_f ** state.marketing_elasticity
    products = []
    for p in state.products:
        f = price_f if s.product_id in (None, p.id) else 1.0
        products.append(replace(p, price=p.price * f, daily_demand=p.daily_demand * f ** p.elasticity * lift))
    return replace(state, products=tuple(products), monthly_marketing=state.monthly_marketing * mkt_f)


def project(state: BusinessState, days: int = 30) -> dict[str, float]:
    """Totals for the period, assuming stock is replenished and conditions stay like recent weeks."""
    units = sum(p.daily_demand * days for p in state.products)
    revenue = sum(p.daily_demand * days * p.price for p in state.products)
    cogs = sum(p.daily_demand * days * p.unit_cost for p in state.products)
    marketing = state.monthly_marketing * days / 30
    return {"units": units, "revenue": revenue, "product cost": cogs,
            "marketing": marketing, "profit": revenue - cogs - marketing}


def warnings(state: BusinessState, days: int = 30) -> list[str]:
    out = []
    outside = [p.id for p in state.products if not p.min_price <= p.price <= p.max_price]
    if outside:
        out.append(f"Price is outside the historical range for products {outside}: less reliable.")
    short = [p.id for p in state.products if p.daily_demand * days > p.stock]
    if short:
        out.append(f"Current stock will not cover {days} days for products {short}: restocking needed.")
    return out
