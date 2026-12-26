import logging
from functools import cache
from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ..agent.graph import build_agent
from ..agent.llm import Gemini
from ..db import get_engine
from ..ml.features import daily_sales
from ..simulation.montecarlo import bootstrap
from ..twin.scenario import project
from ..twin.state import build_state

app = FastAPI(title="TwinMind AI")
lock = Lock()


@cache
def state():
    return build_state(get_engine())


@cache
def agent():
    draws = cache(lambda: bootstrap(daily_sales(get_engine())))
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
    try:
        with lock:  # one simulation at a time keeps the cached setup safe
            turn = agent().invoke({"message": q.message})
    except (Exception, SystemExit):
        logging.exception("chat failed")
        raise HTTPException(502, "Request failed. Check the backend window for details.")
    return {"answer": turn["answer"], "results": turn.get("results", [])}
