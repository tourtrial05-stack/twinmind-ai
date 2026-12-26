import numpy as np
import pytest

from app.db import get_engine
from app.generate import generate, load
from app.ml.elasticity import estimate
from app.ml.features import daily_sales
from app.ml.forecast import evaluate


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    rows, truth = generate(seed=1, days=730, n_products=8)
    engine = get_engine(f"sqlite:///{tmp_path_factory.mktemp('db') / 'ml.db'}")
    load(engine, rows)
    return daily_sales(engine), truth


def test_elasticity_is_close_to_truth(data):
    df, truth = data
    est = estimate(df)
    assert np.mean([abs(est[p] - truth[p]["elasticity"]) for p in truth]) < 0.4


def test_xgboost_beats_seasonal_naive(data):
    scores = evaluate(data[0])[1]
    assert scores["xgboost"]["MAE"] < scores["seasonal naive (last week)"]["MAE"]
