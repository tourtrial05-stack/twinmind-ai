import json

import numpy as np

from ..db import ROOT, get_engine
from .elasticity import estimate
from .features import daily_sales
from .forecast import evaluate


def main():
    df = daily_sales(get_engine())
    raw = json.loads((ROOT / "data" / "ground_truth.json").read_text())
    truth = {int(k): v["elasticity"] for k, v in raw.items()}
    naive, adjusted = estimate(df, controls=False), estimate(df)
    errors = {name: float(np.mean([abs(est[p] - truth[p]) for p in truth]))
              for name, est in [("naive", naive), ("with controls", adjusted)]}
    print("Elasticity: mean absolute error against the true values (lower is better)")
    for name, err in errors.items():
        print(f"  {name:14} {err:.3f}")
    print("\nFirst 5 products   true   naive   controlled")
    for p in sorted(truth)[:5]:
        print(f"  product {p:<6} {truth[p]:6.2f}  {naive[p]:6.2f}  {adjusted[p]:6.2f}")

    model, scores = evaluate(df)
    print("\nDemand forecast, last 90 days (units per product per day)")
    for name, s in scores.items():
        print(f"  {name:28} MAE {s['MAE']:.2f}  RMSE {s['RMSE']:.2f}  WAPE {s['WAPE']:.1%}")

    out = ROOT / "data" / "models"
    out.mkdir(parents=True, exist_ok=True)
    model.save_model(out / "demand_xgb.json")
    (out / "elasticity.json").write_text(json.dumps(adjusted, indent=2))
    report = {"elasticity_error": errors, "forecast": scores}
    (out / "metrics.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
