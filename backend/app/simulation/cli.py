import argparse

from ..db import get_engine
from ..ml.features import daily_sales
from ..twin.scenario import Scenario, apply, warnings
from ..twin.state import build_state
from .montecarlo import bootstrap, sensitivity, simulate


def main():
    ap = argparse.ArgumentParser(description="Compare price strategies with uncertainty")
    ap.add_argument("--prices", type=float, nargs="+", default=[5, 10, 15])
    ap.add_argument("--marketing", type=float, default=0)
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    if a.days < 1:
        ap.error("--days must be at least 1")
    engine = get_engine()
    state = build_state(engine)
    print("Estimating uncertainty (may take a minute)...")
    draws = bootstrap(daily_sales(engine))

    print(f"\nSYNTHETIC DATA. Profit change vs baseline, next {a.days} days (INR)")
    print(f"{'price':>7}{'low (5%)':>12}{'median':>12}{'high (95%)':>12}{'chance better':>15}")
    scenarios = [Scenario(price_pct=p, marketing_pct=a.marketing) for p in a.prices]
    for s in scenarios:
        r = simulate(state, s, draws, a.days)
        print(f"{s.price_pct:>+6.0f}%{r['change_low']:>12,.0f}{r['change']:>12,.0f}"
              f"{r['change_high']:>12,.0f}{r['p_better']:>14.0%}")

    print("\nIf customers are more or less price-sensitive than estimated:")
    print(f"{'price':>7}" + "".join(f"{f'x{k}':>12}" for k in (0.75, 1.0, 1.25, 1.5)))
    for s in scenarios:
        row = sensitivity(state, s, days=a.days)
        print(f"{s.price_pct:>+6.0f}%" + "".join(f"{v:>12,.0f}" for v in row.values()))

    for s in scenarios:
        for w in warnings(apply(state, s), a.days):
            if w.startswith("Price"):
                print(f"\n{s.price_pct:+.0f}%: {w}")


if __name__ == "__main__":
    main()
