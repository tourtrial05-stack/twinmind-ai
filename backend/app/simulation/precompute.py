"""Run at deploy time: the bootstrap is too slow for a small free server."""
import json

from ..db import ROOT, get_engine
from ..ml.features import daily_sales
from .montecarlo import bootstrap

if __name__ == "__main__":
    price, mkt = bootstrap(daily_sales(get_engine()))
    out = ROOT / "data" / "models" / "draws.json"
    out.write_text(json.dumps({"price": price, "marketing": mkt.tolist()}))
    print("Saved", out)
