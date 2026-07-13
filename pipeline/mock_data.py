
"""


Loads a JSON dataset of sample routes (origin, destination, toll
checkpoints + costs) and provides two lookup functions:

- find_route(origin, destination): matches the LLM-extracted origin/
  destination against known routes in the dataset (handles common
  aliases like "Bengaluru" == "Bangalore"). Returns the full route
  record (with real checkpoint names + costs) if matched, else None.

- lookup_toll_cost(checkpoint_name): fallback per-checkpoint cost
  lookup, used only when no full route match is found.
"""

import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "toll_data.json")

with open(_DATA_PATH, "r", encoding="utf-8") as f:
    _DATASET = json.load(f)

_ROUTES = _DATASET["routes"]

_FLAT_CHECKPOINT_COSTS = {
    cp["name"]: cp["cost"] for route in _ROUTES for cp in route["checkpoints"]
}

DEFAULT_TOLL_COST = 50


def _normalize(text):
    return text.strip().lower()


def _matches(place, route_place, aliases):
    place = _normalize(place)
    candidates = [_normalize(route_place)] + [_normalize(a) for a in aliases]
    return any(place == c or place in c or c in place for c in candidates)


def find_route(origin, destination):
    if not origin or not destination:
        return None
    for route in _ROUTES:
        if _matches(origin, route["origin"], route["origin_aliases"]) and _matches(
            destination, route["destination"], route["destination_aliases"]
        ):
            return route
    return None


def lookup_toll_cost(checkpoint_name):
    return _FLAT_CHECKPOINT_COSTS.get(checkpoint_name.strip(), DEFAULT_TOLL_COST)
