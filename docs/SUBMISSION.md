# HackCrib AI — Hackathon Submission

---

## Project Identity

| Field | Value |
| :--- | :--- |
| **Project Name** | HackCrib AI |
| **Tagline** | *Your AI-powered hackathon planning co-pilot* |
| **Category** | Developer Tools / Education / Multi-Agent AI |
| **Framework** | Google Agent Development Kit (ADK) 2.x |
| **Language** | Python 3.12 |
| **Repository** | https://github.com/SeshankTangudu/HackCrib-AI |
| **Demo URL** | `http://localhost:18081` (local) — see [DEMO.md](DEMO.md) for 3-step setup |
| **Demo Video** | *(to be recorded and added before final submission)* |

---

## One-Paragraph Description

HackCrib AI is an intelligent hackathon project planning system powered by Google ADK. Students describe their hackathon in natural language — the problem statement, team composition, time constraints, and technology preferences — and a multi-agent pipeline generates a complete, approved project plan. Six specialized AI agents collaborate via an ADK Workflow: an intelligence agent analyzes hackathon requirements, a tech-stack advisor recommends the right tools, a planning agent designs a sprint roadmap, and a documentation agent drafts submission materials. Before the plan is finalized, a Human-in-the-Loop step gives students the chance to approve or request refinements. The result: a structured, actionable hackathon plan in under 2 minutes of conversation.

---

## ADK Features Used

| Feature | Where | Status |
| :--- | :--- | :---: |
| `LlmAgent` with `mode=chat` | `student_mentor_agent` | ✅ |
| Model callbacks (`before_model`, `after_model`) | Security checkpoint | ✅ |
| ADK `Workflow` with conditional routing | `hackcrib_workflow` | ✅ |
| Custom workflow nodes | `security_checkpoint`, `human_approval_node`, `final_output` | ✅ |
| `RequestInput` (Human-in-the-Loop) | `human_approval_node` | ✅ |
| `AgentTool` (agents calling agents) | `orchestrator_agent` → 4 sub-agents | ✅ |
| Structured output (`output_schema`) | `orchestrator_agent` → `ProjectPlanOutput` | ✅ |
| MCP tool integration (`McpToolset`) | `tech_stack_advisor_agent`, `project_planning_agent` | ✅ |
| A2A protocol support | FastAPI server | ✅ |
| Session state management | `HackCribState` Pydantic schema | ✅ |

---

## Submission Checklist

### Code Quality
- [x] Backend implementation complete and frozen
- [x] No temporary debug code in production files
- [x] All `[DEBUG_]` log statements removed
- [x] `before_model` callback safely handles all part types
- [x] Human approval `ValueError` bug fixed (UUID interrupt_id)
- [x] `.env` excluded from repository via `.gitignore`
- [x] `.env.example` provided for reproducibility

### Repository Structure
- [x] `app/agent.py` — core agent and workflow implementation
- [x] `app/config.py` — configuration
- [x] `app/mcp_server.py` — MCP tool server
- [x] `app/fast_api_app.py` — FastAPI server
- [x] `Dockerfile` — container build
- [x] `Makefile` — development commands
- [x] `pyproject.toml` — dependencies
- [x] `.gitignore` — excludes secrets, logs, venv
- [x] `.env.example` — environment template
- [x] `README.md` — complete project README
- [x] `docs/ARCHITECTURE.md` — system design
- [x] `docs/DEPLOYMENT.md` — deployment guide
- [x] `docs/API.md` — API reference
- [x] `docs/DEMO.md` — demo script
- [x] `docs/PRESENTATION.md` — pitch materials
- [x] `tests/unit/test_dummy.py` — unit test placeholder
- [x] `tests/integration/test_e2e_workflow.py` — end-to-end test

### Documentation
- [x] README describes the project (not generic scaffolding)
- [x] Architecture diagram in `docs/ARCHITECTURE.md`
- [x] Deployment steps documented
- [x] API endpoints documented with examples
- [x] Demo script reproducible by judges

### Demo Assets
- [ ] Demo video recorded *(record using `docs/DEMO.md` script)*
- [ ] Screenshots captured *(Playground with full plan visible)*
- [ ] Demo URL live *(deploy to Cloud Run or provide local instructions)*

---

## Key Technical Decisions

### Why Google ADK Workflow instead of a single LlmAgent?

A single LlmAgent handling all planning tasks would have an unpredictable context window, no type-safe output schema, and no clean mechanism for human approval. The ADK Workflow gives us:
- **Deterministic routing** (security check always runs first)
- **Structured output** (`ProjectPlanOutput` Pydantic schema enforced by `orchestrator_agent`)
- **HITL as a first-class primitive** (`RequestInput` without any custom infrastructure)
- **Refine loops** (the `refine → orchestrator_agent` edge handles unlimited revision cycles)

### Why the rate limiter monkey-patch?

The free-tier Gemini API enforces 5 RPM. Rather than modifying every individual `generate_content` call site, we monkey-patch `Gemini.generate_content_async` at module load time — a single point of control that guarantees every LLM call (including those inside sub-agents) respects the throttle.

### Why MCP instead of inline Python functions?

Using `McpToolset` with a local `StdioConnectionParams` subprocess:
- Keeps tool implementation isolated from agent logic
- Makes it easy to swap for a remote HTTP MCP server in production
- Follows the MCP standard, making tools reusable by other ADK agents

---

## Reproduction Instructions for Judges

```bash
# 1. Clone the repository
git clone https://github.com/SeshankTangudu/HackCrib-AI
cd HackCrib-AI

# 2. Set up environment
cp .env.example .env
# Set GOOGLE_API_KEY in .env

# 3. Install dependencies
uv sync

# 4. Run
make playground

# 5. Open http://localhost:18081
# 6. Follow the demo script in docs/DEMO.md
```

Full demo walkthrough: [`docs/DEMO.md`](DEMO.md)
Architecture deep-dive: [`docs/ARCHITECTURE.md`](ARCHITECTURE.md)
API reference: [`docs/API.md`](API.md)
