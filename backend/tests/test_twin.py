import pytest

from app.twin.scenario import Scenario, apply, project
from app.twin.state import BusinessState, ProductState

STATE = BusinessState((ProductState(1, 100.0, 60.0, 10.0, 500, -2.0, 80.0, 120.0),
                       ProductState(2, 200.0, 100.0, 5.0, 500, -1.0, 150.0, 250.0)), 3000.0, 0.2)


def test_no_change_equals_baseline():
    assert project(apply(STATE, Scenario())) == project(STATE)


def test_price_rise_follows_elasticity_and_keeps_original():
    new = apply(STATE, Scenario(price_pct=10, product_id=1))
    assert new.products[0].daily_demand == pytest.approx(10 * 1.1**-2)
    assert new.products[1] == STATE.products[1]
    assert STATE.products[0].price == 100.0


def test_marketing_cut_lowers_demand_and_cost():
    before, after = project(STATE), project(apply(STATE, Scenario(marketing_pct=-15)))
    assert after["units"] < before["units"] and after["marketing"] < before["marketing"]


def test_unknown_product_is_rejected():
    with pytest.raises(ValueError):
        apply(STATE, Scenario(price_pct=5, product_id=99))
