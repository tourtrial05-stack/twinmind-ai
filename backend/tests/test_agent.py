from app.agent.graph import Intent, build_agent
from tests.test_simulation import DRAWS
from tests.test_twin import STATE


class FakeLLM:
    """Stands in for Gemini, so tests need no key or network."""
    def __init__(self, intent, text="Profit changes as shown."):
        self.intent, self.text = intent, text

    def parse(self, prompt, schema):
        return self.intent

    def write(self, prompt):
        return self.text


def ask(llm):
    return build_agent(llm, STATE, lambda: DRAWS).invoke({"message": "raise prices by 10%"})


def test_runs_simulation_and_explains():
    turn = ask(FakeLLM(Intent(action="simulate", price_changes=[10])))
    assert "Price change +10%" in turn["facts"]
    assert turn["answer"] == "Profit changes as shown."


def test_invented_number_is_hidden():
    turn = ask(FakeLLM(Intent(action="simulate", price_changes=[10]), "Profit rises by 987,654."))
    assert "hidden" in turn["answer"]


def test_clarify_and_bad_input_skip_simulation():
    assert "facts" not in ask(FakeLLM(Intent(action="clarify", question="By how much?")))
    assert "facts" not in ask(FakeLLM(Intent(action="simulate", price_changes=[500])))


def test_results_survive_explanation_failure():
    class Busy(FakeLLM):
        def write(self, prompt):
            raise RuntimeError("503")

    turn = ask(Busy(Intent(action="simulate", price_changes=[10])))
    assert turn["results"] and "still shown" in turn["answer"]
