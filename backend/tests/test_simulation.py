import numpy as np

from app.simulation.montecarlo import sensitivity, simulate
from app.twin.scenario import Scenario
from tests.test_twin import STATE

DRAWS = ([{1: -2.0, 2: -1.0}, {1: -1.8, 2: -1.2}], np.array([0.15, 0.25]))


def test_no_change_has_no_profit_difference():
    r = simulate(STATE, Scenario(), DRAWS)
    assert r["change_low"] == r["change_high"] == 0


def test_range_is_ordered_and_repeatable():
    a = simulate(STATE, Scenario(price_pct=10), DRAWS)
    assert a["low"] <= a["median"] <= a["high"]
    assert a == simulate(STATE, Scenario(price_pct=10), DRAWS)
    assert 0 <= a["p_better"] <= 1


def test_more_price_sensitivity_means_less_profit():
    values = list(sensitivity(STATE, Scenario(price_pct=10)).values())
    assert values == sorted(values, reverse=True)
