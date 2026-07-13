"""
Pipeline orchestrator: chains nodes together in order and produces a
clean final result dict. This is the function Day 2's FastAPI endpoint
will call directly.
"""

from .nodes import (
    llm_extract_route_node,
    extract_guardrail_node,
    toll_lookup_node,
    balance_condition_node,
    llm_summary_node,
    final_guardrail_node,
)

PIPELINE_STEPS = [
    llm_extract_route_node,
    extract_guardrail_node,
    toll_lookup_node,
    balance_condition_node,
    llm_summary_node,
    final_guardrail_node,
]


def run_pipeline(raw_route: str, balance: float) -> dict:
    """
    Runs the full toll-cost prediction pipeline for a single (route, balance)
    input and returns a clean, JSON-serializable result dict.
    """
    context = {
        "raw_route": raw_route,
        "balance": balance,
    }

    for step in PIPELINE_STEPS:
        context = step(context)

    # Shape the final output — this is the contract Day 2's endpoint will expose.
    return {
        "origin": context["origin"],
        "destination": context["destination"],
        "checkpoints": context["checkpoints"],
        "checkpoint_costs": context["checkpoint_costs"],
        "total_toll_cost": context["total_toll_cost"],
        "balance": context["balance"],
        "balance_status": context["balance_status"],
        "balance_after_trip": context.get("balance_after_trip"),
        "shortfall": context.get("shortfall"),
        "summary_message": context["summary_message"],
        "matched_known_route": context.get("matched_known_route", False),
        "guardrail_fallback_used": context.get("guardrail_fallback_used", False),
        "guardrail_problems": context.get("guardrail_problems", []),
        "trace": context["trace"],
    }