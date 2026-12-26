import numpy as np
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models as m
from app.db import get_engine
from app.generate import generate, load


@pytest.fixture(scope="module")
def data():
    return generate(seed=1, days=365, n_products=4)


def test_loads_and_units_reconcile(data, tmp_path):
    rows, _ = data
    engine = get_engine(f"sqlite:///{tmp_path / 't.db'}")
    load(engine, rows)
    with Session(engine) as s:
        units = s.scalar(select(func.sum(m.Transaction.quantity)))
        revenue = s.scalar(select(func.sum(m.Transaction.quantity * m.Transaction.unit_price)))
        reported = s.scalar(select(func.sum(m.BusinessMetric.revenue)))
    assert units > 0
    assert float(revenue) == pytest.approx(float(reported), rel=1e-6)
    with pytest.raises(SystemExit):
        load(engine, rows)


def test_same_seed_same_data(data):
    assert generate(seed=1, days=365, n_products=4)[1] == data[1]


def test_no_negative_stock(data):
    assert min(r["closing_stock"] for r in data[0][m.Inventory]) >= 0
