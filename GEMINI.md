# HackCrib AI — Agent Development Guide

> This file provides project-specific context for AI coding assistants (Gemini CLI, Antigravity, etc.)

---

## ⚠️ Backend Freeze Notice

The backend implementation is **complete and frozen**. Do NOT modify:

- `app/agent.py` — agents, workflow, tools, callbacks, rate limiter
- `app/config.py` — model configuration
- `app/mcp_server.py` — MCP tool server
- `app/fast_api_app.py` — FastAPI server
- `app/app_utils/` — A2A adapter, services
- Workflow routing edges
- Agent prompts or system instructions
- Gemini model selection or integration

Only modify backend code if a **new, reproducible, critical bug** is discovered and confirmed.

---

## Project Summary

**HackCrib AI** is a multi-agent hackathon planning system built on Google ADK 2.x.

- **Root agent**: `student_mentor_agent` — a conversational `LlmAgent` (mode=chat) that collects hackathon context
- **Core tool**: `start_project_planning()` — triggers `hackcrib_workflow` via `ctx.run_node()`
- **Workflow**: `hackcrib_workflow` → 6 nodes → HITL approval → final plan
- **Security**: PII scrubbing + injection detection in `security_checkpoint` and `before_mentor_model` callback
- **Rate limiter**: `RateLimiter` monkey-patches `Gemini.generate_content_async`; enforces 12s minimum interval

---

## Architecture Summary

```
student_mentor_agent (LlmAgent, chat)
    └── Tool: start_project_planning()
            └── ctx.run_node(hackcrib_workflow)
                    ├── security_checkpoint  → safe/unsafe
                    ├── orchestrator_agent   → AgentTool × 4
                    │     ├── hackathon_intelligence_agent
                    │     ├── tech_stack_advisor_agent + MCP
                    │     ├── project_planning_agent + MCP
                    │     └── documentation_agent
                    ├── human_approval_node  → RequestInput (HITL)
                    │     ├── approve → final_output
                    │     └── refine  → orchestrator_agent
                    └── final_output
```

Full diagram: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

---

## Key Files

| File | Purpose |
| :--- | :--- |
| `app/agent.py` | **FROZEN** — all agents, workflow nodes, tools, callbacks |
| `app/config.py` | **FROZEN** — reads `GEMINI_MODEL` from env |
| `app/mcp_server.py` | **FROZEN** — `search_tech_docs`, `discover_apis`, `validate_dependencies` |
| `app/fast_api_app.py` | **FROZEN** — FastAPI + ADK + A2A routes |
| `docs/ARCHITECTURE.md` | Architecture documentation |
| `docs/DEPLOYMENT.md` | Deployment guide |
| `docs/API.md` | API endpoint reference |
| `.env.example` | Environment template — copy to `.env` before running |

---

## Known Constraints

| Constraint | Detail |
| :--- | :--- |
| **Free-tier quota** | `gemini-2.5-flash` = 20 req/day. One full workflow = ~8–12 calls. Use `gemini-2.5-flash-lite` for more headroom. |
| **Rate limiter** | 12-second minimum between `generate_content_async` calls. Full workflow takes ~90–120 seconds. |
| **MCP subprocess** | `tech_stack_advisor_agent` and `project_planning_agent` require the MCP server subprocess to be available. |
| **Human approval** | `human_approval_node` uses `RequestInput` with a UUID interrupt_id (auto-generated). Do NOT hardcode `interrupt_id`. |

---

## Development Commands

| Command | Purpose |
| :--- | :--- |
| `make playground` | ADK Playground with hot-reload on port 18081 |
| `make run` | Raw FastAPI server on port 8000 |
| `make test` | Run all tests |
| `uv run pytest tests/unit` | Unit tests only |
| `uv run pytest tests/integration -v -s` | Integration tests (requires API quota) |
| `agents-cli lint` | Code quality checks |
| `agents-cli deploy` | Deploy to Agent Runtime |

---

## What IS Safe to Modify

| Area | Examples |
| :--- | :--- |
| **Documentation** | `README.md`, `docs/`, `GEMINI.md` |
| **Tests** | `tests/unit/`, `tests/integration/` |
| **`.env.example`** | Adding new documented variables |
| **`Makefile`** | Adding new convenience targets |
| **Deployment config** | `Dockerfile`, `agents-cli-manifest.yaml` (with care) |

---

## Operational Guidelines

- **Run Python with `uv`**: `uv run python script.py`
- **Never change the model** in `app/config.py` unless explicitly asked
- **Stop on repeated errors**: If the same error appears 3+ times, fix the root cause
- **Do not add `import datetime`** inside hot function bodies (performance)
- **Do not add global mutable state** without documenting thread-safety implications
