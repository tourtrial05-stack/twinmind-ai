"""One-day-ahead demand forecasting, scored on the last 90 days (never used in training)."""
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

FEATURES = ["product_id", "log_price", "promo", "weekend", "log_marketing",
            "sin1", "cos1", "sin2", "cos2", "lag7", "avg28"]


def evaluate(df, test_days: int = 90):
    cutoff = df["day"].max() - pd.Timedelta(days=test_days)
    # Stockout days hide true demand, so they are left out of training and scoring.
    ok = ~df["stocked_out"].astype(bool) & df["lag7"].notna() & df["avg28"].notna()
    train, test = df[ok & (df["day"] <= cutoff)], df[ok & (df["day"] > cutoff)]
    model = XGBRegressor(objective="count:poisson", n_estimators=400, max_depth=4,
                         learning_rate=0.03, subsample=0.8, random_state=42)
    model.fit(train[FEATURES], train["quantity"])

    def score(pred):
        err = test["quantity"] - pred
        return {"MAE": float(err.abs().mean()), "RMSE": float(np.sqrt((err**2).mean())),
                "WAPE": float(err.abs().sum() / test["quantity"].sum())}

    return model, {"seasonal naive (last week)": score(test["lag7"]),
                   "xgboost": score(model.predict(test[FEATURES]))}
