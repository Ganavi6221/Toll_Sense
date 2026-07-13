# Toll Cost Prediction API

A small AI-powered pipeline that takes a route description and a wallet
balance, predicts the toll cost for that trip, checks it against the
balance, and returns a plain-English summary.

## Live Demo

- **Frontend:** https://toll-sense.vercel.app
- **Backend API docs:** https://toll-sense.onrender.com/docs


## What it does

Given input like:
```json
{ "route": "Bangalore to Mysore via NICE road", "balance": 500 }
```

It returns something like:
```json
{
  "origin": "Bangalore",
  "destination": "Mysore via NICE road",
  "checkpoints": ["Bangalore Toll Plaza", "NICE Road Toll"],
  "total_toll_cost": 160,
  "balance": 500,
  "balance_status": "sufficient",
  "balance_after_trip": 340,
  "summary_message": "Your trip from Bangalore to Mysore will cost ₹160 in tolls — your balance of ₹500 covers it comfortably."
}
```

## How it works

```
raw_route ──▶ [LLM: extract checkpoints] ──▶ [Guardrail: validate JSON]
                                                      │
                                                      ▼
                                          [Toll lookup / sum cost]
                                                      │
                                                      ▼
                                     [Condition branch: balance >= cost?]
                                                      │
                                                      ▼
                                          [LLM: generate summary]
                                                      │
                                                      ▼
                                        [Final guardrail: sanity-check output]
                                                      │
                                                      ▼
                                              final JSON result
```

- **2 LLM calls** (Claude): one to parse the free-text route into structured
  toll checkpoints, one to generate the human-readable summary.
- **2 guardrails**: validate the LLM's JSON output and catch malformed
  responses (falls back safely instead of crashing); sanity-check the
  final numbers before returning them.
- **1 condition branch**: sufficient vs. insufficient balance.

## Project structure

```
toll-pipeline/
  main.py                   # FastAPI app — single POST endpoint
  run_pipeline.py           # CLI script to run the pipeline manually
  requirements.txt
  pipeline/
    llm_client.py           # Claude API wrapper (has a MOCK mode, see below)
    mock_data.py            # Toll cost lookup data
    nodes.py                # The 6 pipeline steps
    pipeline.py             # Orchestrator — chains the steps together
```



| Component | Status |
|---|---|
| LLM pipeline (extraction, guardrails, summary) | calls Claude API |
| FastAPI backend | Default API keys
| Toll cost data (routes, checkpoints, prices) | small sample dataset, not live NHAI/FASTag data |
| Balance | user-supplied number, not a real NPCI/UPI wallet  |

## Setup

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

pip install -r requirements.txt
```

## Running the pipeline directly (no server)

```bash
python run_pipeline.py
```

Runs 4 test cases through the pipeline and prints the results. Works with
**zero API key** — see "Mock mode" below.

## Running the API

```bash
uvicorn main:app --reload --port 8000
```

Test it:
```bash
curl -X POST http://localhost:8000/predict-toll-cost \
  -H "Content-Type: application/json" \
  -d '{"route": "Bangalore to Mysore via NICE road", "balance": 500}'
```

Interactive docs: http://localhost:8000/docs
Health check: `GET /health`

## Mock mode (Claude API optional)

If `ANTHROPIC_API_KEY` isn't set, `llm_client.py` automatically returns
deterministic canned responses instead of calling Claude. This means the
whole pipeline — including the guardrails — is fully testable and demoable
with zero setup and zero cost.

To use the real Claude API:
```bash
export ANTHROPIC_API_KEY=your_key_here   # Mac/Linux
$env:ANTHROPIC_API_KEY="your_key_here"   # Windows PowerShell
```

## Status / what's next

Working: pipeline logic, guardrails, FastAPI endpoint.
Not yet built: real mock JSON/CSV dataset (currently a tiny hardcoded
dict), React frontend, edge-case hardening, demo recording.