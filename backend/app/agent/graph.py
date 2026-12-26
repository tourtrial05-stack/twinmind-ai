"""understand -> run tools (Python) -> explain. The LLM never calculates."""
import logging
import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from ..twin.scenario import Scenario, apply, project, warnings
from ..simulation.montecarlo import sensitivity, simulate


class Intent(BaseModel):
    action: Literal["simulate", "clarify", "unsupported"]
    price_changes: list[float] = Field(default_factory=list, description="percent, one per strategy")
    marketing_pct: float = 0
    product_id: int | None = None
    days: int = 30
    question: str = Field(default="", description="question to ask when action is clarify")


class Turn(TypedDict, total=False):
    message: str
    intent: Intent
    facts: str
    results: list[dict]
    answer: str


UNDERSTAND = """Turn the business question into the schema.
Supported: price changes (all products or ONE product id), marketing budget changes, comparisons.
A decrease is negative. For marketing-only questions use price_changes [0].
If a needed amount is missing, use clarify. Supplier failures, inventory planning,
budget allocation and anything else are unsupported.
Question: {message}"""

EXPLAIN = """Answer the business question in under 120 words of plain paragraphs.
Use ONLY numbers that appear in FACTS, written exactly as there. Do not calculate or round.
Say what drives the result, mention the main risk and recommend a next step.
The data is synthetic.
Question: {message}
FACTS:
{facts}"""


def numbers(text: str) -> set[float]:
    return {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def invented_numbers(answer: str, allowed: str) -> set[float]:
    """Catches made-up figures. It cannot tell whether a real figure is used correctly."""
    return numbers(answer) - numbers(allowed)


def make_facts(state, intent: Intent, draws) -> tuple[str, list[dict]]:
    results = []
    lines = [f"Period: {intent.days} days. Currency: INR. Marketing change: {intent.marketing_pct:+g}%.",
             "Applies to: " + (f"product {intent.product_id}" if intent.product_id else "all products")]
    before = project(state, intent.days)
    for price in intent.price_changes:
        s = Scenario(price, intent.marketing_pct, intent.product_id)
        new = apply(state, s)
        after = project(new, intent.days)
        r = simulate(state, s, draws, intent.days)
        risk = sensitivity(state, s, (1.25,), intent.days)[1.25]
        results.append({"price_pct": price, "baseline": before, "scenario": after,
                        "median": float(r["change"]), "low": float(r["change_low"]),
                        "high": float(r["change_high"]), "if_more_sensitive": float(risk),
                        "warnings": warnings(new, intent.days)})
        lines.append(f"\nPrice change {price:+g}%:")
        lines += [f"  {k}: {before[k]:,.0f} -> {after[k]:,.0f}" for k in before]
        lines.append(f"  simulated profit change: median {r['change']:,.0f}, "
                     f"range {r['change_low']:,.0f} to {r['change_high']:,.0f}")
        lines.append(f"  profit change if customers are 25% more price-sensitive: {risk:,.0f}")
        lines += [f"  warning: {w}" for w in warnings(new, intent.days)]
    return "\n".join(lines), results


def build_agent(llm, state, get_draws):
    def understand(t: Turn):
        return {"intent": llm.parse(UNDERSTAND.format(message=t["message"]), Intent)}

    def run(t: Turn):
        i = t["intent"]
        if i.action == "clarify":
            return {"answer": i.question or "Which change, and by how much?"}
        if i.action == "unsupported":
            return {"answer": "I can only simulate price and marketing changes so far."}
        ok = (1 <= i.days <= 365 and 1 <= len(i.price_changes) <= 5
              and all(-50 <= p <= 100 for p in i.price_changes) and -90 <= i.marketing_pct <= 200)
        if not ok:
            return {"answer": "Use up to 5 price changes (-50% to +100%), marketing -90% to +200%, 1-365 days."}
        try:
            facts, results = make_facts(state, i, get_draws())
            return {"facts": facts, "results": results}
        except ValueError as e:
            return {"answer": str(e)}

    def explain(t: Turn):
        try:
            text = llm.write(EXPLAIN.format(message=t["message"], facts=t["facts"]))
        except Exception:  # the calculated results must survive an LLM outage
            logging.exception("explanation failed")
            return {"answer": "Gemini could not write an explanation just now. The calculated results are still shown."}
        if invented_numbers(text, t["facts"] + t["message"]):
            text = "(Explanation hidden: it contained numbers not found in the results.)"
        return {"answer": text}

    g = StateGraph(Turn)
    g.add_node("understand", understand)
    g.add_node("run", run)
    g.add_node("explain", explain)
    g.add_edge(START, "understand")
    g.add_edge("understand", "run")
    g.add_conditional_edges("run", lambda t: "explain" if t.get("facts") else END, ["explain", END])
    g.add_edge("explain", END)
    return g.compile()
