# HackCrib AI — Architecture

> **Version**: 1.0.0 | **Framework**: Google ADK 2.x | **Runtime**: Python 3.12

---

## 1. Overview

HackCrib AI is a **multi-agent hackathon planning system** built on the [Google Agent Development Kit (ADK)](https://adk.dev/). It guides students from an initial conversation about their hackathon to a fully approved, structured project plan — with a **Human-in-the-Loop (HITL)** approval step before the final plan is locked in.

### Core design principles

| Principle | Implementation |
| :--- | :--- |
| **Conversational onboarding** | `student_mentor_agent` uses `mode="chat"` to collect context naturally |
| **Structured multi-agent planning** | `hackcrib_workflow` orchestrates 4 specialized LlmAgents |
| **Human-in-the-Loop control** | `human_approval_node` pauses with `RequestInput`; user approves or refines |
| **Security by default** | PII scrubbing + prompt injection detection on every input |
| **Rate-limit aware** | Monkey-patched `Gemini.generate_content_async` enforces 12s minimum interval |
| **MCP tool integration** | Tech and planning agents use local MCP server for doc search and API discovery |
| **A2A protocol support** | Full [Agent-to-Agent protocol](https://a2a-protocol.org/) via FastAPI routes |

---

## 2. System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│  User  (ADK Playground / A2A Client / curl)                     │
└────────────────────────┬────────────────────────────────────────┘
                         │  HTTP POST /run_sse  (SSE stream)
┌────────────────────────▼────────────────────────────────────────┐
│  FastAPI Server  (app/fast_api_app.py)                          │
│  • ADK web routes   • A2A protocol routes   • /feedback         │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│  student_mentor_agent  (LlmAgent, mode=chat)                    │
│                                                                 │
│  Callbacks:                                                     │
│  ├── before_model_callback → security_checkpoint()             │
│  │     PII scrub (email, secrets) + injection keyword block    │
│  └── after_model_callback → logs turn completion               │
│                                                                 │
│  State schema: HackCribState                                    │
│  Tool: start_project_planning()                                 │
└──────────┬──────────────────────────────────────────────────────┘
           │  ctx.run_node(hackcrib_workflow, node_input=state)
           │  (called from start_project_planning tool)
┌──────────▼──────────────────────────────────────────────────────┐
│  hackcrib_workflow  (ADK Workflow)                              │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  START                                                  │   │
│  │    ↓                                                    │   │
│  │  security_checkpoint()  ──unsafe──▶  security_error_node│   │
│  │    │ safe                                               │   │
│  │    ↓                                                    │   │
│  │  orchestrator_agent  (LlmAgent, output_schema=ProjectPlanOutput)
│  │    │  Tools (AgentTool):                                │   │
│  │    ├──▶ hackathon_intelligence_agent                    │   │
│  │    ├──▶ tech_stack_advisor_agent  ──▶ [MCP: search_tech_docs, discover_apis]
│  │    ├──▶ project_planning_agent   ──▶ [MCP: validate_dependencies]
│  │    └──▶ documentation_agent                            │   │
│  │    ↓  (ProjectPlanOutput stored in state["project_plan"])   │
│  │  human_approval_node()  ──▶ RequestInput (HITL pause)  │   │
│  │    │ approve                    │ refine                │   │
│  │    ↓                           └──▶ orchestrator_agent  │   │
│  │  final_output()                                        │   │
│  │    yields Event(content=...) with formatted plan       │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Agent Roster

| Agent | Type | Role | Tools |
| :--- | :--- | :--- | :--- |
| `student_mentor_agent` | `LlmAgent` (chat) | Conversational onboarding; collects hackathon context and triggers planning | `start_project_planning` |
| `orchestrator_agent` | `LlmAgent` | Coordinates the 4 sub-agents; synthesizes `ProjectPlanOutput` | `AgentTool` × 4 |
| `hackathon_intelligence_agent` | `LlmAgent` | Analyzes hackathon description, extracts scoring criteria and deadlines | — |
| `tech_stack_advisor_agent` | `LlmAgent` | Recommends technology stack given constraints and skills | MCP: `search_tech_docs`, `discover_apis` |
| `project_planning_agent` | `LlmAgent` | Designs sprint roadmap and task allocation | MCP: `validate_dependencies` |
| `documentation_agent` | `LlmAgent` | Generates README outline and submission checklists | — |

---

## 4. Workflow Nodes

| Node | Type | Description |
| :--- | :--- | :--- |
| `security_checkpoint` | Sync function | PII scrubbing (email, secrets regex) + prompt injection detection; routes `safe`/`unsafe` |
| `security_error_node` | Generator | Yields a formatted security error `Event` and terminates |
| `orchestrator_agent` | `LlmAgent` (via Workflow) | Multi-agent coordination; produces `ProjectPlanOutput` |
| `human_approval_node` | Async generator | Pauses with `RequestInput`; resumes with user's approve/refine decision |
| `final_output` | Generator | Formats and yields the fully approved project plan as a rich Markdown `Event` |

---

## 5. Data Flow

```
User message
    │
    ▼
student_mentor_agent collects:
    • hackathon_description
    • problem_statement
    • skills_profile
    • team_size, available_hours, preferred_technologies
    │
    ▼ (tool invocation)
start_project_planning():
    1. Calls Gemini structured extraction → MentorAgentOutput
    2. Merges fields into HackCribState
    3. ctx.run_node(hackcrib_workflow, node_input=HackCribState)
    │
    ▼
hackcrib_workflow executes:
    security_checkpoint → orchestrator_agent → human_approval_node
    │
    ├── (HITL pause) → User types "approve" or refinement feedback
    │
    ▼
    final_output → yields formatted plan Event
    │
    ▼
start_project_planning returns result string to student_mentor_agent
    │
    ▼
student_mentor_agent generates final conversational wrap-up
    │
    ▼
SSE stream delivers all events to Playground
```

---

## 6. State Schema

```python
class HackCribState(BaseModel):
    hackathon_description: str = ""
    problem_statement: str = ""
    skills_profile: str = ""
    team_size: int = 1
    available_hours: int = 36
    preferred_technologies: str = ""
    orchestrator_feedback: str = ""    # populated on refine path
    project_plan: dict = {}            # ProjectPlanOutput dict after orchestrator
    refinement_count: int = 0
    approved: bool = False
    ready_to_plan: bool = False
    student_profile: StudentProfile    # persisted across turns
    mentor_output: Any = None
```

---

## 7. Security Design

### Input validation (workflow node)
- **Prompt injection**: Blocks inputs containing `"ignore previous instructions"`, `"system prompt"`, `"override instructions"`, `"you are now a"`
- **PII scrubbing**: Redacts email addresses (`[REDACTED_EMAIL]`) and credential-like patterns (`[REDACTED_SECRET]`)
- **Audit log**: Every request produces a structured `AUDIT_LOG` entry with timestamp, session ID, and outcome

### Callback security (LlmAgent)
- `before_mentor_model` callback runs `security_checkpoint()` on every LLM input turn
- Safely handles all part types (`FunctionCall`, `FunctionResponse`, text) via `getattr(part, 'text', None)`

---

## 8. Rate Limiter Design

The free-tier Gemini API enforces 5 RPM and 20 requests/day per model. The `RateLimiter` class enforces a minimum 12-second gap between consecutive `generate_content_async` calls:

```python
class RateLimiter:
    min_interval: float = 12.0   # seconds between calls
    _lock: asyncio.Lock           # per-event-loop, lazy-initialized

async def acquire():
    # acquires lock, sleeps remaining time if < 12s since last call
```

`Gemini.generate_content_async` is monkey-patched at module load to pass all calls through the rate limiter. The structured extraction call inside `start_project_planning` also calls `rate_limiter.acquire()` explicitly before using the raw `api_client`.

---

## 9. MCP Tool Integration

The project runs a **local MCP server** (`app/mcp_server.py`) as a subprocess using `StdioConnectionParams`. Two `McpToolset` instances filter which tools are exposed to which agents:

| Toolset | Agents | Tools |
| :--- | :--- | :--- |
| `tech_stack_mcp_toolset` | `tech_stack_advisor_agent` | `search_tech_docs`, `discover_apis` |
| `planner_mcp_toolset` | `project_planning_agent` | `validate_dependencies` |

---

## 10. A2A Protocol

The server exposes full [Agent-to-Agent (A2A) protocol](https://a2a-protocol.org/) support via `app/app_utils/a2a.py`, mounted at `/a2a/app`. The agent card is available at:

```
GET /a2a/app/.well-known/agent-card.json
```

---

## 11. Key Files

| File | Purpose |
| :--- | :--- |
| `app/agent.py` | All agents, workflow, nodes, tools, callbacks, rate limiter |
| `app/config.py` | `AgentConfig` dataclass; reads model from env |
| `app/mcp_server.py` | Local MCP server with `search_tech_docs`, `discover_apis`, `validate_dependencies` |
| `app/fast_api_app.py` | FastAPI server; ADK web routes + A2A routes + `/feedback` |
| `app/app_utils/` | A2A adapter, reasoning engine adapter, telemetry, services |
| `.env.example` | Environment variable template |
| `pyproject.toml` | Dependencies and tool configuration |
| `Dockerfile` | Container build for Cloud Run / Agent Runtime deployment |
