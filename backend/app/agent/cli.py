from functools import cache

from ..db import get_engine
from ..ml.features import daily_sales
from ..simulation.montecarlo import bootstrap
from ..twin.state import build_state
from .graph import build_agent
from .llm import Gemini


def main():
    llm = Gemini()
    engine = get_engine()
    state = build_state(engine)

    @cache
    def draws():
        print("Estimating uncertainty (first time only)...")
        return bootstrap(daily_sales(engine))

    agent = build_agent(llm, state, draws)
    print("TwinMind (synthetic data). Ask a what-if question, or type exit.")
    print("Each question is independent: include all the details.")
    while (message := input("\nYou: ").strip()).lower() not in {"exit", "quit"}:
        if not message:
            continue
        try:
            turn = agent.invoke({"message": message})
        except Exception as e:  # network, quota or model errors must not end the session
            print(f"Request failed ({type(e).__name__}): {str(e)[:300]}")
            continue
        if turn.get("facts"):
            print("\n--- Calculated results ---\n" + turn["facts"])
        print("\nTwinMind:", turn["answer"])


if __name__ == "__main__":
    main()
