"""
Node definitions for the toll-cost prediction pipeline.

Each node is a plain function: (context: dict) -> dict
It reads what it needs from `context`, does its job, writes results back
into `context`, appends a trace entry, and returns the context.

This keeps things simple and dependency-free (no external workflow engine),
easy to unit test, and easy to wrap in FastAPI on Day 2.
"""

import json
import re

from .llm_client import LLMClient
from .mock_data import lookup_toll_cost, find_route

MAX_SANE_TOLL_COST = 2000   # a single trip shouldn't realistically exceed this
MIN_SANE_TOLL_COST = 0

_llm = LLMClient()


def _trace(context: dict, node: str, note: str):
    context.setdefault("trace", []).append({"node": node, "note": note})


def _strip_json_fences(text: str) -> str:
    """LLMs sometimes wrap JSON in ```json ... ``` even when told not to."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text)
    text = re.sub(r"```$", "", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Node 1: LLM route extraction
# ---------------------------------------------------------------------------
def llm_extract_route_node(context: dict) -> dict:
    raw_route = context["raw_route"]
    raw_text = _llm.extract_route_points(raw_route)
    context["_raw_extract_response"] = raw_text
    _trace(context, "llm_extract_route", f"raw response: {raw_text[:200]}")
    return context


# ---------------------------------------------------------------------------
# Node 2: Guardrail on the extraction output
# ---------------------------------------------------------------------------
def extract_guardrail_node(context: dict) -> dict:
    raw_text = _strip_json_fences(context.get("_raw_extract_response", ""))

    parsed = None
    try:
        parsed = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        parsed = None

    valid = (
        isinstance(parsed, dict)
        and isinstance(parsed.get("checkpoints"), list)
        and len(parsed["checkpoints"]) > 0
        and all(isinstance(c, str) and c.strip() for c in parsed["checkpoints"])
    )

    if valid:
        context["origin"] = parsed.get("origin", "Unknown Origin")
        context["destination"] = parsed.get("destination", "Unknown Destination")
        context["checkpoints"] = parsed["checkpoints"]
        _trace(context, "extract_guardrail", "PASSED — valid checkpoint list")
    else:
        # Safe fallback so the pipeline never crashes on a malformed LLM response.
        context["origin"] = "Unknown Origin"
        context["destination"] = "Unknown Destination"
        context["checkpoints"] = ["Highway Toll Plaza"]
        context["guardrail_fallback_used"] = True
        _trace(context, "extract_guardrail",
               "FAILED validation — fell back to default single checkpoint")

    return context


# ---------------------------------------------------------------------------
# Node 3: Toll lookup / calculation
# ---------------------------------------------------------------------------
def toll_lookup_node(context: dict) -> dict:
    # Prefer a real, full route match from our mock dataset — this is what
    # makes different origin/destination pairs produce genuinely different,
    # realistic-looking checkpoint lists and costs (Day 3 goal).
    route = find_route(context.get("origin", ""), context.get("destination", ""))

    if route:
        checkpoints = [cp["name"] for cp in route["checkpoints"]]
        costs = {cp["name"]: cp["cost"] for cp in route["checkpoints"]}
        context["checkpoints"] = checkpoints
        context["matched_known_route"] = True
    else:
        checkpoints = context["checkpoints"]
        costs = {cp: lookup_toll_cost(cp) for cp in checkpoints}
        context["matched_known_route"] = False

    total = sum(costs.values())
    context["checkpoint_costs"] = costs
    context["total_toll_cost"] = total
    _trace(context, "toll_lookup",
           f"matched_known_route={context['matched_known_route']} costs={costs} total={total}")
    return context



# ---------------------------------------------------------------------------
# Node 4: Condition branch (balance sufficiency)
# ---------------------------------------------------------------------------
def balance_condition_node(context: dict) -> dict:
    balance = context["balance"]
    total_cost = context["total_toll_cost"]

    if balance >= total_cost:
        context["balance_status"] = "sufficient"
        context["balance_after_trip"] = round(balance - total_cost, 2)
    else:
        context["balance_status"] = "insufficient"
        context["balance_after_trip"] = None
        context["shortfall"] = round(total_cost - balance, 2)

    _trace(context, "balance_condition", f"status={context['balance_status']}")
    return context


# ---------------------------------------------------------------------------
# Node 5: LLM summary generation
# ---------------------------------------------------------------------------
def llm_summary_node(context: dict) -> dict:
    summary = _llm.generate_summary(context)
    context["summary_message"] = summary.strip()
    _trace(context, "llm_summary", f"message: {summary[:200]}")
    return context


# ---------------------------------------------------------------------------
# Node 6: Final guardrail on full output
# ---------------------------------------------------------------------------
def final_guardrail_node(context: dict) -> dict:
    problems = []

    total_cost = context.get("total_toll_cost")
    if not isinstance(total_cost, (int, float)) or not (
        MIN_SANE_TOLL_COST <= total_cost <= MAX_SANE_TOLL_COST
    ):
        problems.append(f"total_toll_cost out of sane bounds: {total_cost}")
        context["total_toll_cost"] = min(max(total_cost or 0, MIN_SANE_TOLL_COST), MAX_SANE_TOLL_COST)

    balance = context.get("balance")
    if not isinstance(balance, (int, float)) or balance < 0:
        problems.append(f"balance invalid: {balance}")
        context["balance"] = max(balance or 0, 0)

    summary = context.get("summary_message", "")
    if not summary or len(summary) > 500:
        problems.append("summary_message missing or too long — replacing with safe default")
        context["summary_message"] = (
            f"Estimated toll cost: ₹{context['total_toll_cost']}. "
            f"Balance status: {context.get('balance_status', 'unknown')}."
        )

    context["guardrail_problems"] = problems
    _trace(context, "final_guardrail",
           "PASSED — no issues" if not problems else f"issues found and corrected: {problems}")
    return context