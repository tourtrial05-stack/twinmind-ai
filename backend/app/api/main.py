import json
import logging
import time
from collections import deque
from functools import cache
from threading import Lock

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..agent.graph import build_agent
from ..agent.llm import Gemini
from ..db import ROOT, get_engine
from ..ml.features import daily_sales
from ..simulation.montecarlo import bootstrap
from ..twin.scenario import project
from ..twin.state import build_state

app = FastAPI(title="TwinMind AI")
lock = Lock()


@cache
def state():
    return build_state(get_engine())


def load_draws():
    path = ROOT / "data" / "models" / "draws.json"
    if not path.exists():
        return bootstrap(daily_sales(get_engine()))
    saved = json.loads(path.read_text())
    return [{int(k): v for k, v in d.items()} for d in saved["price"]], np.array(saved["marketing"])


recent: deque[float] = deque()


def check_rate(limit: int = 8):
    """Shared by all visitors, to protect the free Gemini quota."""
    now = time.monotonic()
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= limit:
        raise HTTPException(429, "Too many questions. Try again in a minute.")
    recent.append(now)


@cache
def agent():
    draws = cache(load_draws)
    return build_agent(Gemini(), state(), draws)


class Question(BaseModel):
    message: str = Field(min_length=1, max_length=500)


@app.get("/api/overview")
def overview():
    with lock:
        s = state()
    cover = [p.stock / p.daily_demand for p in s.products if p.daily_demand > 0]
    return {**project(s, 30), "products": len(s.products), "low_stock": sum(d < 14 for d in cover)}


@app.post("/api/chat")
def chat(q: Question):
    check_rate()
    try:
        with lock:  # one simulation at a time keeps the cached setup safe
            turn = agent().invoke({"message": q.message})
    except (Exception, SystemExit):
        logging.exception("chat failed")
        raise HTTPException(502, "Request failed. Check the backend window for details.")
    return {"answer": turn["answer"], "results": turn.get("results", [])}


# In deployment the built web page is served by this same app. Keep this last.
if (ROOT / "frontend" / "dist").exists():
    app.mount("/", StaticFiles(directory=ROOT / "frontend" / "dist", html=True))
