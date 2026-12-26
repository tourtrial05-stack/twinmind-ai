"""Synthetic e-commerce data with a KNOWN price elasticity and a deliberate confounder.

Season raises both demand and price, so a naive price-vs-sales regression is biased.
"""
import argparse
import json
from datetime import date, timedelta

import numpy as np
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from . import models as m
from .db import ROOT, get_engine

CATEGORIES = {"Electronics": (1500, -1.8), "Home": (800, -1.3), "Fashion": (600, -2.2), "Beauty": (400, -1.0)}
CHANNELS = {"search": 0.5, "social": 0.3, "email": 0.2}


def generate(seed: int = 42, days: int = 730, n_products: int = 20):
    rng = np.random.default_rng(seed)
    start = date(2025, 1, 1)
    rows = {k: [] for k in (m.Company, m.Supplier, m.Product, m.Customer, m.Order,
                            m.Transaction, m.Inventory, m.MarketingCampaign, m.BusinessMetric)}
    truth = {}
    rows[m.Company].append(dict(id=1, name="DemoKart (synthetic)", is_synthetic=True))
    for s in range(1, 6):
        rows[m.Supplier].append(dict(id=s, company_id=1, name=f"Supplier {s}",
                                     lead_time_days=int(rng.integers(4, 12)),
                                     reliability=round(float(rng.uniform(0.85, 0.99)), 3)))
    for c in range(1, 2001):
        rows[m.Customer].append(dict(id=c, company_id=1,
                                     segment=str(rng.choice(["new", "regular", "loyal"], p=[.4, .4, .2]))))

    dates = [start + timedelta(d) for d in range(days)]
    season = np.array([1 + 0.3 * np.cos(2 * np.pi * (d.timetuple().tm_yday - 310) / 365) for d in dates])
    spend = {}
    for i, d in enumerate(dates):
        month = d.replace(day=1)
        if month not in spend:
            spend[month] = 300_000 * season[i] * rng.uniform(0.7, 1.3)
    for month, total in spend.items():
        for ch, share in CHANNELS.items():
            rows[m.MarketingCampaign].append(dict(company_id=1, channel=ch, month=month,
                                                  spend=round(float(total * share), 2)))

    revenue, cogs = np.zeros(days), np.zeros(days)
    order_id = 0
    cats = list(CATEGORIES)
    for p in range(1, n_products + 1):
        cat = cats[(p - 1) % len(cats)]
        mid_price, mid_elast = CATEGORIES[cat]
        base = round(float(mid_price * rng.uniform(0.7, 1.3)), 2)
        cost = round(base * float(rng.uniform(0.45, 0.65)), 2)
        elast = round(float(mid_elast + rng.uniform(-0.2, 0.2)), 3)
        demand0 = float(rng.uniform(4, 14))
        supplier = rows[m.Supplier][(p - 1) % 5]
        rows[m.Product].append(dict(id=p, company_id=1, supplier_id=supplier["id"], name=f"{cat} item {p}",
                                    category=cat, base_price=base, unit_cost=cost))
        truth[p] = {"elasticity": elast}
        stock, arriving = int(demand0 * 30), {}
        factor = 1.0
        for i, d in enumerate(dates):
            if i % 14 == 0:
                factor = float(rng.uniform(0.85, 1.15))
            promo = bool(rng.random() < 0.08)
            price = round(base * factor * (1 + 0.25 * (season[i] - 1)) * (0.85 if promo else 1), 2)
            mkt = (spend[d.replace(day=1)] / 300_000) ** 0.2
            weekend = 1.2 if d.weekday() >= 5 else 1.0
            mean = demand0 * (price / base) ** elast * season[i] * weekend * mkt * (1.15 if promo else 1)
            demand = int(rng.poisson(mean))
            stock += arriving.pop(i, 0)
            sold = min(demand, stock)
            stock -= sold
            if not arriving and stock < demand0 * 14:
                delay = 0 if rng.random() < supplier["reliability"] else 5
                arriving[i + supplier["lead_time_days"] + delay] = int(demand0 * 30)
            rows[m.Inventory].append(dict(product_id=p, day=d, closing_stock=stock, price=price,
                                          on_promo=promo, stocked_out=demand > sold))
            revenue[i] += sold * price
            cogs[i] += sold * cost
            left = sold
            while left:
                qty = min(left, int(rng.integers(1, 4)))
                order_id += 1
                rows[m.Order].append(dict(id=order_id, customer_id=int(rng.integers(1, 2001)), order_date=d))
                rows[m.Transaction].append(dict(order_id=order_id, product_id=p, quantity=qty, unit_price=price))
                left -= qty

    for i, d in enumerate(dates):
        month = d.replace(day=1)
        in_month = sum(1 for x in dates if x.replace(day=1) == month)
        mk = spend[month] / in_month
        rows[m.BusinessMetric].append(dict(company_id=1, day=d, revenue=round(float(revenue[i]), 2),
                                           cogs=round(float(cogs[i]), 2), marketing=round(float(mk), 2),
                                           profit=round(float(revenue[i] - cogs[i] - mk), 2)))
    return rows, truth


def load(engine, rows, reset: bool = False):
    if reset:
        m.Base.metadata.drop_all(engine)
    m.Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        if session.scalar(select(func.count()).select_from(m.Company)):
            raise SystemExit("Database already has data. Re-run with --reset to replace it.")
        for model, data in rows.items():
            session.execute(insert(model), data)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="delete existing tables first")
    args = ap.parse_args()
    (ROOT / "data").mkdir(exist_ok=True)
    rows, truth = generate()
    load(get_engine(), rows, args.reset)
    (ROOT / "data" / "ground_truth.json").write_text(json.dumps(truth, indent=2))
    for model, data in rows.items():
        print(f"{model.__tablename__:22}{len(data):>8}")
