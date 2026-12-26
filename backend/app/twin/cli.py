import argparse

from ..db import get_engine
from .scenario import Scenario, apply, project, warnings
from .state import build_state


def main():
    ap = argparse.ArgumentParser(description="Compare a what-if scenario with the baseline")
    ap.add_argument("--price", type=float, default=0, help="price change in percent")
    ap.add_argument("--marketing", type=float, default=0, help="marketing change in percent")
    ap.add_argument("--product", type=int, help="apply the price change to one product id")
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    if a.days < 1:
        ap.error("--days must be at least 1")
    base = build_state(get_engine())
    new = apply(base, Scenario(a.price, a.marketing, a.product))
    before, after = project(base, a.days), project(new, a.days)
    print(f"SYNTHETIC DATA. Next {a.days} days, whole company (INR)\n")
    print(f"{'':14}{'baseline':>14}{'scenario':>14}{'change':>10}")
    for key, old in before.items():
        pct = f"{(after[key] - old) / abs(old):+.1%}" if old else "n/a"
        print(f"{key:14}{old:>14,.0f}{after[key]:>14,.0f}{pct:>10}")
    for w in warnings(new, a.days):
        print("\nWarning:", w)


if __name__ == "__main__":
    main()
