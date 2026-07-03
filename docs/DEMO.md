# HackCrib AI — Demo Script

> **Time required**: ~10 minutes for a full end-to-end run
> **Audience**: Hackathon judges, evaluators, technical reviewers

---

## Prerequisites

- Python 3.11+ with `uv` installed
- A valid `GOOGLE_API_KEY` with available quota (see quota note below)
- Repository cloned and `.env` configured

> **Quota note**: A full workflow run consumes ~8–12 Gemini API calls. The free-tier `gemini-2.5-flash` model allows 20 calls/day. Use `gemini-2.5-flash-lite` for higher free-tier limits.

---

## Setup (2 minutes)

```bash
# 1. Clone
git clone https://github.com/SeshankTangudu/HackCrib-AI
cd HackCrib-AI

# 2. Configure
cp .env.example .env
# Edit .env and set GOOGLE_API_KEY=your-key-here

# 3. Install
uv sync

# 4. Launch
make playground
# OR: uv run adk web app --host 127.0.0.1 --port 18081
```

Open **[http://localhost:18081](http://localhost:18081)** → select the **`app`** agent.

---

## Demo Walkthrough

### Step 1 — Start a new session

Click **"New Session"** in the Playground sidebar.

---

### Step 2 — Introduce the hackathon (Turn 1)

Type the following into the chat:

```
I want to participate in a 36-hour hackathon called "EduTech Innovation Challenge 2026".

The problem statement is: Remote student teams struggle to collaborate on group projects — they lack real-time coordination tools, have poor task visibility, and experience communication gaps.

My team:
- 1 FastAPI backend developer
- 2 React frontend developers
- 1 designer with Figma skills

We have 36 hours and prefer using React, FastAPI, and WebSockets.

Please help me plan a strong project for this hackathon.
```

**What you should see**:
- `student_mentor_agent` responds, confirms understanding of the context, and asks if you are ready to generate the project plan.

---

### Step 3 — Trigger the planning workflow (Turn 2)

```
Yes, everything is ready. Please generate a complete project plan now.
```

**What happens internally** (visible in the Playground event stream):
1. `student_mentor_agent` invokes the `start_project_planning` tool
2. Tool calls Gemini to extract structured context → `HackCribState`
3. `hackcrib_workflow` starts: `security_checkpoint` → `orchestrator_agent`
4. `orchestrator_agent` calls 4 sub-agents sequentially:
   - `hackathon_intelligence_agent` → analyzes hackathon and scoring criteria
   - `tech_stack_advisor_agent` → recommends React + FastAPI + WebSockets + Docker
   - `project_planning_agent` → creates 36-hour sprint roadmap
   - `documentation_agent` → drafts README outline
5. `human_approval_node` pauses and presents the draft plan

**What you should see** (after ~30–90 seconds):
A draft plan appears in the chat containing:
- Project name proposal
- Top 3 idea variations
- Selected architecture details
- Recommended tech stack
- Sprint milestones
- An approval prompt at the bottom

---

### Step 4 — Review and approve the plan

Read the draft plan. Then type:

```
approve
```

**What happens**:
- `human_approval_node` routes to `final_output`
- `final_output` formats the complete approved plan with all sections
- `start_project_planning` tool returns the result to `student_mentor_agent`
- `student_mentor_agent` generates a conversational wrap-up

**What you should see**:
A fully formatted Markdown plan containing:
```
🎉 Hackathon Project Plan Approved!

💡 Evaluated Ideas
⚙️ Selected Implementation Details
🛠️ Recommended Technology Stack
📅 Development Roadmap
🏆 Sprint Checkpoints
```

---

### Step 5 — Optional: Request refinement instead

Instead of "approve" in Step 4, type:

```
Please change the primary database from SQLite to PostgreSQL, and add a WebRTC milestone for video calls in the final 6 hours.
```

**What happens**:
- `human_approval_node` routes to `orchestrator_agent` (refine path)
- `orchestrator_agent` re-runs with the refinement feedback injected into state
- A revised plan is presented for another approval round

---

## What Each Agent Demonstrates

| Agent | ADK Feature Demonstrated |
| :--- | :--- |
| `student_mentor_agent` | LlmAgent with `mode=chat`, callbacks (`before_model`, `after_model`) |
| `hackcrib_workflow` | ADK Workflow with conditional routing |
| `security_checkpoint` | Custom workflow node with route output |
| `orchestrator_agent` | LlmAgent with structured output schema (`ProjectPlanOutput`) |
| `hackathon_intelligence_agent` | LlmAgent as `AgentTool` inside orchestrator |
| `tech_stack_advisor_agent` | LlmAgent + MCP toolset integration |
| `project_planning_agent` | LlmAgent + MCP toolset integration |
| `human_approval_node` | `RequestInput` HITL interrupt + approve/refine routing |
| `final_output` | Workflow terminal node emitting rich Event |

---

## Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `429 RESOURCE_EXHAUSTED` | Daily API quota exhausted | Wait 24h or use a different API key / paid key |
| Response takes >2 minutes | Rate limiter: 12s × ~8 calls = 96s minimum | This is expected on free tier; wait for completion |
| Playground shows no reply after approve | Old session state | Start a new session |
| `ValueError: No function call event found` | Running old code before the fix | Confirm `app/agent.py` has no `interrupt_id="user_decision"` |

---

## Demo Video Script (2-minute version)

1. **(0:00)** Show the empty Playground — "This is HackCrib AI, a multi-agent hackathon planning system built on Google ADK."
2. **(0:15)** Type Turn 1 — "I describe my hackathon: problem statement, team, time limit."
3. **(0:30)** Show the mentor agent's response — "The mentor agent confirms context and offers to start planning."
4. **(0:45)** Type "Yes, generate the plan" — "I trigger the planning workflow."
5. **(1:00)** Show the event stream expanding — "Six agents execute in sequence: security check, orchestrator, four specialists."
6. **(1:30)** Show the HITL pause — "The system pauses and shows me the draft plan for review."
7. **(1:45)** Type "approve" — "I approve. The final plan is generated and returned."
8. **(2:00)** Show the final plan — "Complete 36-hour hackathon plan with tech stack, roadmap, and sprint checkpoints."
