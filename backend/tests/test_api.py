from fastapi.testclient import TestClient

from app.api import main
from app.agent.graph import Intent, build_agent
from tests.test_agent import FakeLLM
from tests.test_simulation import DRAWS
from tests.test_twin import STATE


def test_chat_returns_chart_data(monkeypatch):
    fake = build_agent(FakeLLM(Intent(action="simulate", price_changes=[5, 10])), STATE, lambda: DRAWS)
    monkeypatch.setattr(main, "agent", lambda: fake)
    body = TestClient(main.app).post("/api/chat", json={"message": "compare 5% and 10%"}).json()
    assert [r["price_pct"] for r in body["results"]] == [5, 10]


def test_empty_message_is_rejected():
    assert TestClient(main.app).post("/api/chat", json={"message": ""}).status_code == 422
