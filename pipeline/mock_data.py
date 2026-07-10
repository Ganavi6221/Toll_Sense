"""
Day 1 placeholder toll data.

This is intentionally tiny and hardcoded — Day 3's job is to replace this
with a proper JSON/CSV-backed lookup with many more routes/toll points.
Keep the function signature the same so Day 3 is a drop-in swap.
"""

TOLL_COSTS = {
    "Electronic City Toll Plaza": 65,
    "Electronic City Toll": 65,
    "NICE Road Toll": 95,
    "Bangalore Toll Plaza": 65,
    "Highway Toll Plaza": 50,
    "Hosur Road Toll": 45,
    "Mysore Road Toll": 70,
}

DEFAULT_TOLL_COST = 50  # fallback for unrecognized checkpoints


def lookup_toll_cost(checkpoint_name: str) -> int:
    return TOLL_COSTS.get(checkpoint_name.strip(), DEFAULT_TOLL_COST)
