"""
Thin wrapper around the Anthropic API.

Runs in one of two modes:
- LIVE mode: real calls to Claude, used when ANTHROPIC_API_KEY is set.
- MOCK mode: deterministic canned responses, used when no key is present.
  This lets you develop/test the pipeline logic without burning API calls,
  and lets graders/interviewers run it with zero setup.

Set MOCK_LLM=1 in the environment to force mock mode even if a key exists.
"""

import os
import json
import re

try:
    import anthropic
except ImportError:
    anthropic = None

MODEL = "claude-sonnet-4-6"


def _is_mock_mode() -> bool:
    if os.environ.get("MOCK_LLM") == "1":
        return True
    return not os.environ.get("ANTHROPIC_API_KEY")


class LLMClient:
    def __init__(self):
        self.mock = _is_mock_mode()
        if not self.mock:
            self.client = anthropic.Anthropic()

    def extract_route_points(self, raw_route: str) -> str:
        """
        LLM Node #1: turn a free-text route into structured JSON
        of toll checkpoints. Returns raw text (guardrail parses/validates it).
        """
        if self.mock:
            return self._mock_extract(raw_route)

        system = (
            "You extract toll checkpoints from an Indian road trip description. "
            "Respond ONLY with valid JSON, no prose, no markdown fences, in this exact shape:\n"
            '{"origin": "...", "destination": "...", "checkpoints": ["...", "..."]}\n'
            "checkpoints should be well-known toll plaza / highway names you can infer "
            "from the route (e.g. 'Electronic City Toll', 'NICE Road Toll'). "
            "If you are unsure of exact plazas, infer 2-4 plausible checkpoint names "
            "based on the route description. Never leave checkpoints empty."
        )
        resp = self.client.messages.create(
            model=MODEL,
            max_tokens=300,
            system=system,
            messages=[{"role": "user", "content": raw_route}],
        )
        return resp.content[0].text

    def generate_summary(self, context: dict) -> str:
        """
        LLM Node #2: produce a short, friendly summary message for the user
        based on the fully computed pipeline context.
        """
        if self.mock:
            return self._mock_summary(context)

        system = (
            "You write a single short, friendly sentence (max 40 words) summarizing "
            "a toll trip cost estimate for a driver in India. Be concrete with numbers. "
            "Do not add disclaimers or extra commentary. Plain text only."
        )
        user_msg = json.dumps({
            "origin": context.get("origin"),
            "destination": context.get("destination"),
            "checkpoints": context.get("checkpoints"),
            "total_toll_cost": context.get("total_toll_cost"),
            "balance": context.get("balance"),
            "balance_status": context.get("balance_status"),
        })
        resp = self.client.messages.create(
            model=MODEL,
            max_tokens=150,
            system=system,
            messages=[{"role": "user", "content": user_msg}],
        )
        return resp.content[0].text.strip()

    # ---------- mock helpers (no network, deterministic) ----------

    def _mock_extract(self, raw_route: str) -> str:
        # Very simple deterministic "parser" so mock mode still varies by input.
        raw_route = (raw_route or "").strip()
        if not raw_route:
            # Empty/garbage input: return something the guardrail node will reject,
            # forcing the safe-fallback path rather than crashing.
            return json.dumps({"origin": "", "destination": "", "checkpoints": []})

        parts = re.split(r"\bto\b|->|–|-", raw_route, flags=re.IGNORECASE)
        origin = parts[0].strip() if parts and parts[0].strip() else "Unknown Origin"
        destination = parts[1].strip() if len(parts) > 1 and parts[1].strip() else "Unknown Destination"
        first_word = origin.split()[0] if origin.split() else "Highway"
        checkpoints = [f"{first_word} Toll Plaza", "Highway Toll Plaza"]
        return json.dumps({
            "origin": origin,
            "destination": destination,
            "checkpoints": checkpoints,
        })

    def _mock_summary(self, context: dict) -> str:
        status = context.get("balance_status")
        cost = context.get("total_toll_cost")
        bal = context.get("balance")
        if status == "sufficient":
            return (f"Your trip from {context.get('origin')} to {context.get('destination')} "
                    f"will cost ₹{cost} in tolls — your balance of ₹{bal} covers it comfortably.")
        return (f"Your trip from {context.get('origin')} to {context.get('destination')} "
                f"will cost ₹{cost} in tolls, but your balance of ₹{bal} is not enough — "
                f"please top up before you travel.")