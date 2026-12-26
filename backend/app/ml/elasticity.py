"""Price elasticity per product: the price coefficient of a Poisson regression."""
from sklearn.linear_model import PoissonRegressor

CONTROLS = ["sin1", "cos1", "sin2", "cos2", "weekend", "promo", "log_marketing"]


def estimate(df, controls: bool = True) -> dict[int, float]:
    cols = ["log_price"] + (CONTROLS if controls else [])
    out = {}
    # Stockout days are dropped: recorded sales there are below true demand.
    for pid, g in df[~df["stocked_out"].astype(bool)].groupby("product_id"):
        x = g[cols] - g[cols].mean()
        model = PoissonRegressor(alpha=0, max_iter=1000).fit(x, g["quantity"])
        out[int(pid)] = float(model.coef_[0])
    return out
