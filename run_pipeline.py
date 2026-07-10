"""
Day 1 manual test harness.

Run: python3 run_pipeline.py

Runs the pipeline against a handful of test inputs and prints the result.
Works in MOCK mode with no API key (deterministic canned LLM responses),
and in LIVE mode automatically once you set ANTHROPIC_API_KEY.
"""

import json
import os
from pipeline.pipeline import run_pipeline

TEST_CASES = [
    {"route": "Bangalore to Mysore via NICE road", "balance": 500},
    {"route": "Electronic City to Hosur", "balance": 30},
    {"route": "Bangalore to Chennai highway", "balance": 1000},
    {"route": "", "balance": 100},  # edge case: empty route
]


def main():
    mode = "MOCK" if not os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("MOCK_LLM") == "1" else "LIVE"
    print(f"=== Running pipeline in {mode} mode ===\n")

    for i, case in enumerate(TEST_CASES, 1):
        print(f"--- Test case {i}: route='{case['route']}', balance={case['balance']} ---")
        result = run_pipeline(case["route"], case["balance"])
        printable = {k: v for k, v in result.items() if k != "trace"}
        print(json.dumps(printable, indent=2))
        print(f"(trace had {len(result['trace'])} steps)\n")


if __name__ == "__main__":
    main()