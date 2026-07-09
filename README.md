# Toll Cost Prediction Pipeline — Day 1

## What this is
A node-based pipeline that takes a route description + wallet balance and
predicts toll cost, whether the balance covers it, and a plain-English summary.

## Pipeline structure
```
raw_route ──▶ [LLM: extract checkpoints] ──▶ [Guardrail: validate JSON]
                                                      │
                                                      ▼
                                          [Toll lookup / sum cost]
                                                      │
                                                      ▼
                                     [Condition branch: balance >= cost?]
                                          /                        \
                                 sufficient                  insufficient
                                          \                        /
                                                      ▼
                                          [LLM: generate summary]
                                                      │
                                                      ▼
                                        [Final guardrail: sanity-check output]
                                                      │
                                                      ▼
                                              final JSON result
```

## Files
- `pipeline/llm_client.py` — Claude API wrapper. Has a **MOCK mode** that runs
  with zero API key so the pipeline is testable/demoable offline.
- `pipeline/mock_data.py` — placeholder toll cost lookup (Day 3 replaces this
  with a real JSON/CSV file).
- `pipeline/nodes.py` — the 6 pipeline nodes (2 LLM calls, 2 guardrails, 1
  lookup, 1 condition branch).
- `pipeline/pipeline.py` — orchestrator, chains nodes in order.
- `run_pipeline.py` — CLI harness, manually triggers the pipeline on 4 test
  inputs (including an empty-route edge case).

## How to run
```bash
pip install -r requirements.txt
python3 run_pipeline.py
```

Runs in **MOCK mode** automatically (no key needed) — deterministic canned
LLM responses so you can test pipeline logic/guardrails without API cost.

To run against the real Claude API:
```bash
export ANTHROPIC_API_KEY=your_key_here
python3 run_pipeline.py
```

## What the guardrails actually do
1. **Extraction guardrail** — if the LLM's JSON is malformed, empty, or
   missing checkpoints, the pipeline doesn't crash — it falls back to a
   safe default single checkpoint and flags `guardrail_fallback_used: true`.
2. **Final guardrail** — clamps toll cost / balance to sane numeric bounds,
   and replaces the LLM summary with a safe templated one if it's missing
   or absurdly long.

## Known limitation (by design, for now)
Toll costs are looked up from a tiny hardcoded dict (`mock_data.py`) — this
gets replaced with a proper mock JSON/CSV dataset in Day 3.

## Day 2: FastAPI wrapper
`main.py` wraps `pipeline.run_pipeline()` in a single POST endpoint. No
pipeline logic lives in `main.py` — it's purely an HTTP transport layer.

### Run it
```bash
uvicorn main:app --reload --port 8000
```

### Test it
```bash
curl -X POST http://localhost:8000/predict-toll-cost \
  -H "Content-Type: application/json" \
  -d '{"route": "Bangalore to Mysore via NICE road", "balance": 500}'
```

Interactive docs (auto-generated): http://localhost:8000/docs

Health check: `GET /health`

Bad input (empty route) is rejected at the API boundary with a `400`,
rather than always returning `200` and letting the pipeline guardrail
paper over it.

## Next: Day 3
Replace `mock_data.py`'s tiny hardcoded dict with a real JSON/CSV file of
sample routes, toll points, and costs.