# HackCrib AI — Multi-Agent Workflow Diagrams (Mermaid Source)

## Usage

Paste any code block below into [mermaid.live](https://mermaid.live) for live preview and PNG export.

---

## 1. Multi-Agent Workflow (Main Flow)

```mermaid
flowchart TD
    A([👤 Student Starts Conversation]) --> B

    subgraph Mentor["🎓 student_mentor_agent  ·  LlmAgent mode=chat"]
        B["Collect context progressively\nhackathon · problem · team · hours · tech"]
        B -->|"All required fields gathered"| C["Call start_project_planning()"]
    end

    C --> D

    subgraph Workflow["⚙️ hackcrib_workflow  ·  ADK Workflow"]
        D["🔐 security_checkpoint\nPII scrub · injection detection"]
        D -->|unsafe| E["⚠️ security_error_node\nTerminate with alert"]
        D -->|safe| F

        subgraph Orchestration["🧠 orchestrator_agent  ·  output_schema: ProjectPlanOutput"]
            F["Analyze inputs &\ndelegate to sub-agents"]
            F --> G["🏆 hackathon_intelligence_agent\nExtract scoring criteria\n& submission requirements"]
            F --> H["⚙️ tech_stack_advisor_agent\nRecommend stack\n+ MCP: search_tech_docs\n+ MCP: discover_apis"]
            F --> I["📅 project_planning_agent\nDesign sprint roadmap\n+ MCP: validate_dependencies"]
            F --> J["📄 documentation_agent\nGenerate README outline\n& submission checklist"]
            G & H & I & J --> K["Synthesize\nProjectPlanOutput"]
        end

        K --> L

        subgraph HITL["👤 human_approval_node  ·  RequestInput"]
            L["Present draft plan\nto student for review"]
            L -->|"'approve'"| M["✅ final_output\nRender full Markdown plan"]
            L -->|"Refinement text"| N["Update orchestrator_feedback\nin state"]
            N --> F
        end
    end

    M --> O([🎉 Plan Delivered to Student])

    style A fill:#1a1a2e,color:#fff,stroke:#4285F4
    style B fill:#4285F4,color:#fff,stroke:#4285F4
    style C fill:#2d5a27,color:#fff,stroke:#34A853
    style D fill:#7b2d00,color:#fff,stroke:#EA4335
    style E fill:#3d0000,color:#ff6b6b,stroke:#EA4335
    style F fill:#1a3a6b,color:#fff,stroke:#4285F4
    style G fill:#0d3349,color:#fff,stroke:#00BCD4
    style H fill:#0d3349,color:#fff,stroke:#00BCD4
    style I fill:#0d3349,color:#fff,stroke:#00BCD4
    style J fill:#0d3349,color:#fff,stroke:#00BCD4
    style K fill:#1a3a6b,color:#fff,stroke:#4285F4
    style L fill:#4a2060,color:#fff,stroke:#9C27B0
    style M fill:#1b4332,color:#fff,stroke:#34A853
    style N fill:#3d2060,color:#fff,stroke:#9C27B0
    style O fill:#34A853,color:#fff,stroke:#34A853
```

---

## 2. Human Approval Flow (Detailed HITL Sequence)

```mermaid
sequenceDiagram
    actor Student
    participant Mentor as 🎓 student_mentor_agent
    participant Tool as 🔧 start_project_planning()
    participant WF as ⚙️ hackcrib_workflow
    participant Orch as 🧠 orchestrator_agent
    participant Agents as 🤖 4 Specialist Agents
    participant HITL as 👤 human_approval_node
    participant Final as ✅ final_output

    Student->>Mentor: Describe hackathon + team (multi-turn)
    Note over Mentor: Builds student profile<br/>Checks ready_to_plan flag
    Mentor->>Tool: start_project_planning()
    Tool->>Tool: Extract MentorAgentOutput<br/>Merge fields into HackCribState
    Tool->>WF: ctx.run_node(hackcrib_workflow, node_input=HackCribState)

    WF->>WF: security_checkpoint (PII + injection)
    WF->>Orch: route = "safe"

    Orch->>Agents: Delegate (AgentTool calls)
    Agents-->>Orch: hackathon criteria, tech stack,<br/>sprint roadmap, docs outline

    Orch-->>WF: ProjectPlanOutput (validated Pydantic schema)
    WF->>HITL: Pass ProjectPlanOutput as node_input

    HITL-->>Student: 📋 Draft plan +\n"approve or describe changes"

    alt ✅ Student approves
        Student->>HITL: "approve"
        HITL->>Final: Event(route="approve", state.approved=True)
        Final-->>Student: 🎉 Full formatted Markdown plan
        Final-->>Tool: return result string
        Tool-->>Mentor: "Project planning workflow completed!"
        Mentor-->>Student: Conversational wrap-up

    else 🔄 Student requests refinement
        Student->>HITL: "Change the database to PostgreSQL"
        HITL->>WF: Event(route="refine",\nstate.orchestrator_feedback="Change DB...",\nstate.refinement_count += 1)
        WF->>Orch: Re-run with updated state
        Orch->>Agents: Re-delegate with feedback
        Agents-->>Orch: Revised plan
        Orch-->>HITL: Revised ProjectPlanOutput
        HITL-->>Student: 📋 Updated draft + "approve or refine?"
    end
```

---

## 3. Security Checkpoint Flow

```mermaid
flowchart LR
    IN([Input Text]) --> A

    A{"Contains injection\nkeyword?"}
    A -->|Yes| B["AUDIT_LOG severity=CRITICAL\nroute='unsafe'"]
    B --> C["⚠️ security_error_node\nEvent: Security Exception"]

    A -->|No| D["Regex: scrub email\nREDACTED_EMAIL"]
    D --> E["Regex: scrub credentials\nREDACTED_SECRET"]
    E --> F["AUDIT_LOG severity=INFO\nroute='safe'"]
    F --> G([Scrubbed text\npassed downstream])

    style IN fill:#1a1a2e,color:#fff,stroke:#4285F4
    style A fill:#7b2d00,color:#fff,stroke:#EA4335
    style B fill:#3d0000,color:#ff6b6b,stroke:#EA4335
    style C fill:#3d0000,color:#ff6b6b,stroke:#EA4335
    style D fill:#2d2d00,color:#fff,stroke:#FBBC05
    style E fill:#2d2d00,color:#fff,stroke:#FBBC05
    style F fill:#2d5a27,color:#fff,stroke:#34A853
    style G fill:#34A853,color:#fff,stroke:#34A853
```

---

## 4. State Machine (HackCribState transitions)

```mermaid
stateDiagram-v2
    [*] --> Empty: Session created

    Empty --> Collecting: Student sends first message
    Collecting --> Collecting: Missing fields → ask follow-up
    Collecting --> ReadyToPlan: hackathon_description\n+ problem_statement\n+ skills_profile gathered

    ReadyToPlan --> Planning: start_project_planning() called
    Planning --> SecurityCheck: security_checkpoint runs
    SecurityCheck --> Terminated: unsafe input
    SecurityCheck --> Orchestrating: safe input

    Orchestrating --> AwaitingApproval: ProjectPlanOutput generated\nrefinement_count=0

    AwaitingApproval --> Approved: "approve" received\napproved=True
    AwaitingApproval --> Refining: Refinement text received\norchestrator_feedback=text\nrefinement_count += 1
    Refining --> Orchestrating: Re-run orchestrator

    Approved --> [*]: final_output delivered
    Terminated --> [*]: Security error shown
```
