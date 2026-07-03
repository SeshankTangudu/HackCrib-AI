# HackCrib AI — Presentation Materials

> **Format**: Slide-by-slide talking points for a 5–7 minute hackathon pitch

---

## Slide 1 — Title

**HackCrib AI**
*Your AI-powered hackathon planning co-pilot*

Built with **Google Agent Development Kit (ADK)**

**Talking points**:
- Introduce the project name and its purpose in one sentence.
- "HackCrib AI takes a student from zero — just a hackathon description and a team — to a complete, approved project plan in under 2 minutes."

---

## Slide 2 — The Problem

### Students waste the first hours of every hackathon

- ⏳ 3–6 hours spent debating what to build
- 🤔 Uncertainty about which tech stack fits the timeline
- 📋 No structured roadmap → missed milestones and last-minute chaos
- 🚫 Poor task allocation across team members with different skills

> *"The best hackathon teams don't win because they're smarter — they win because they start building sooner."*

---

## Slide 3 — The Solution

### HackCrib AI: Multi-agent planning in minutes

1. **Describe** your hackathon — problem statement, team skills, available hours
2. **Plan** — 6 specialized AI agents collaborate to generate a complete project plan
3. **Approve** — review the draft, request refinements, or approve to lock it in
4. **Build** — start with a clear roadmap, tech stack, and sprint schedule

**Result**: From idea to actionable plan in **< 2 minutes** of conversation.

---

## Slide 4 — Technical Architecture

### Built on Google ADK — 8 ADK features in one project

```
student_mentor_agent  (LlmAgent, chat mode)
        │
        │ Tool: start_project_planning()
        ▼
hackcrib_workflow  (ADK Workflow)
    ├── security_checkpoint        ← Custom workflow node
    ├── orchestrator_agent         ← Structured output schema
    │   ├── hackathon_intelligence_agent  ← AgentTool
    │   ├── tech_stack_advisor_agent      ← AgentTool + MCP tools
    │   ├── project_planning_agent        ← AgentTool + MCP tools
    │   └── documentation_agent           ← AgentTool
    ├── human_approval_node        ← RequestInput (HITL)
    └── final_output               ← Terminal workflow node
```

**ADK features used**:
- ✅ LlmAgent with callbacks
- ✅ ADK Workflow with conditional routing
- ✅ Human-in-the-Loop (`RequestInput`)
- ✅ AgentTool (agents calling agents)
- ✅ Structured output (`output_schema`)
- ✅ MCP tool integration
- ✅ A2A Protocol support
- ✅ Rate limiter (monkey-patch pattern)

---

## Slide 5 — Live Demo

> *Run the demo live or show the recording from `docs/DEMO.md`*

**Demo flow** (2 minutes):
1. Open ADK Playground
2. Describe a real hackathon ("EduTech Innovation Challenge, 36 hours, 4-person team")
3. Trigger planning with "Yes, generate the plan"
4. Watch 6 agents collaborate in real time
5. Review the draft plan
6. Type "approve" → see the final plan appear

**Key moments to highlight**:
- The event stream showing each agent contributing
- The HITL pause where a human reviews the AI-generated plan
- The approve/refine branching
- The final formatted Markdown output

---

## Slide 6 — What Makes This Different

| Feature | HackCrib AI | Generic LLM chat |
| :--- | :---: | :---: |
| Specialized agents per domain | ✅ | ❌ |
| Human approval before final output | ✅ | ❌ |
| Security: PII scrubbing + injection detection | ✅ | ❌ |
| Refinement loop until approved | ✅ | ❌ |
| A2A protocol interoperability | ✅ | ❌ |
| Deployable to Cloud Run / Agent Runtime | ✅ | ❌ |

---

## Slide 7 — Google ADK Impact

### Why ADK was the right framework

- **Workflow orchestration** made multi-agent sequencing declarative, not imperative
- **RequestInput (HITL)** gave us a first-class human approval step with zero extra infrastructure
- **AgentTool** let us compose specialist agents without writing routing code
- **MCP integration** connected real tool servers with one `McpToolset` call
- **A2A protocol** made the agent interoperable with other ADK agents out of the box

> *"ADK let us focus on what the agents should do — not how to wire them together."*

---

## Slide 8 — Team & What's Next

### Team

| Name | Role |
| :--- | :--- |
| **Seshank Tangudu** | Project Lead · AI Workflow Design · Backend Development · Multi-Agent Architecture · Testing · Documentation · Deployment |

### Future directions
- 🌐 Multi-language support for international hackathons
- 📊 Historical plan analytics (past hackathon success patterns)
- 🔗 Direct integrations: GitHub repo creation, Jira board setup, Figma template generation
- 🏫 Institution dashboard for mentors to track student teams

---

## Q&A Preparation

**Q: How does the system know when to stop collecting context?**
> The `student_mentor_agent` is prompted to detect when all required fields (hackathon description, team, hours, technologies) are present before calling the planning tool. It will ask clarifying questions otherwise.

**Q: What prevents prompt injection?**
> Every input passes through `security_checkpoint` which blocks known injection patterns (`"ignore previous instructions"`, `"system prompt"`, etc.) and scrubs PII before any LLM call.

**Q: Can this scale?**
> The architecture is stateless. The current bottleneck is the free-tier Gemini API quota. With a paid API key, the system supports concurrent sessions with no changes.

**Q: Does it work with different hackathon formats (24h, 48h, themed)?**
> Yes — all parameters are dynamic. The agents receive the actual hours and theme and generate plans accordingly.

**Q: How does the refinement loop work?**
> If the user types anything other than "approve" at the HITL step, the workflow routes back to `orchestrator_agent` with the user's feedback injected into state. The orchestrator re-plans with that constraint.
