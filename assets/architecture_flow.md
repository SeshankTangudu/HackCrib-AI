# HackCrib AI — System Architecture Diagram (Mermaid Source)

## Usage

Paste the Mermaid code block below into any Mermaid-compatible renderer:
- [mermaid.live](https://mermaid.live) — for live editing and PNG export
- GitHub markdown code blocks (` ```mermaid `)
- VS Code Mermaid Preview extension

---

## Overall System Architecture

```mermaid
flowchart TD
    subgraph Client["Client Layer"]
        U([👤 Student / Judge])
        A2A([🔌 A2A Client])
    end

    subgraph Server["FastAPI Server · fast_api_app.py"]
        S1["/run_sse · /run"]
        S2["/a2a/app · A2A Protocol"]
        S3["/feedback"]
    end

    subgraph Root["Root Agent Layer"]
        SMA["🎓 student_mentor_agent\nLlmAgent · mode=chat\nstate_schema: HackCribState"]
        CB1["🛡️ before_model_callback\nsecurity_checkpoint\nPII scrub · injection detect"]
        CB2["📝 after_model_callback\nturn logging"]
        TOOL["🔧 start_project_planning()\nctx.run_node()"]
    end

    subgraph Workflow["hackcrib_workflow · ADK Workflow"]
        SC["🔐 security_checkpoint\nPII + injection rules"]
        SEN["⚠️ security_error_node\nTerminate"]
        OA["🧠 orchestrator_agent\noutput_schema: ProjectPlanOutput"]
        HAN["👤 human_approval_node\nRequestInput · HITL pause"]
        FO["✅ final_output\nFormatted Markdown Event"]
    end

    subgraph Specialists["Specialist Sub-Agents · AgentTool"]
        HIA["🏆 hackathon_intelligence_agent\nAnalyze criteria & scoring"]
        TSA["⚙️ tech_stack_advisor_agent\n+ MCP: search_tech_docs\n+ MCP: discover_apis"]
        PPA["📅 project_planning_agent\n+ MCP: validate_dependencies"]
        DA["📄 documentation_agent\nREADME · checklist"]
    end

    subgraph MCP["MCP Tool Server · mcp_server.py"]
        M1["search_tech_docs\n(framework, query)"]
        M2["discover_apis\n(category)"]
        M3["validate_dependencies\n(dependencies)"]
    end

    U -->|"HTTP SSE"| S1
    A2A -->|"A2A Protocol"| S2
    S1 & S2 & S3 --> SMA
    SMA --- CB1
    SMA --- CB2
    SMA -->|"Tool call"| TOOL
    TOOL -->|"ctx.run_node"| SC

    SC -->|"unsafe"| SEN
    SC -->|"safe"| OA
    OA --> HIA & TSA & PPA & DA
    TSA -->|"stdio"| M1 & M2
    PPA -->|"stdio"| M3
    HIA & TSA & PPA & DA --> OA
    OA --> HAN
    HAN -->|"approve"| FO
    HAN -->|"refine + feedback"| OA

    style U fill:#1a1a2e,color:#fff,stroke:#4285F4
    style A2A fill:#1a1a2e,color:#fff,stroke:#34A853
    style SMA fill:#4285F4,color:#fff,stroke:#4285F4
    style CB1 fill:#7b2d00,color:#fff,stroke:#EA4335
    style CB2 fill:#2d5a27,color:#fff,stroke:#34A853
    style TOOL fill:#1b4332,color:#fff,stroke:#34A853
    style SC fill:#7b2d00,color:#fff,stroke:#EA4335
    style SEN fill:#3d0000,color:#ff6b6b,stroke:#EA4335
    style OA fill:#1a3a6b,color:#fff,stroke:#4285F4
    style HAN fill:#4a2060,color:#fff,stroke:#9C27B0
    style FO fill:#1b4332,color:#fff,stroke:#34A853
    style HIA fill:#0d3349,color:#fff,stroke:#00BCD4
    style TSA fill:#0d3349,color:#fff,stroke:#00BCD4
    style PPA fill:#0d3349,color:#fff,stroke:#00BCD4
    style DA fill:#0d3349,color:#fff,stroke:#00BCD4
    style M1 fill:#1a1a1a,color:#FF6B35,stroke:#FF6B35
    style M2 fill:#1a1a1a,color:#FF6B35,stroke:#FF6B35
    style M3 fill:#1a1a1a,color:#FF6B35,stroke:#FF6B35
```

---

## Image Generation Prompt — System Architecture Diagram

For a publication-quality, rendered architecture diagram image:

```
A clean, dark-themed system architecture diagram for "HackCrib AI", a multi-agent AI system.

Style: Publication quality, suitable for a technical README. Dark background (#0d1117). All text in white or light gray. Connection arrows in blue (#4285F4) with small directional arrowheads. Node boxes have subtle rounded corners and colored left-border accents.

Layout (top-to-bottom):
Row 1 — "User / ADK Playground" box (dark navy, blue border)
  ↓ HTTP SSE arrow
Row 2 — "FastAPI Server" box (dark gray, gray border) labeled "/run_sse · /run · /a2a"
  ↓ arrow
Row 3 — "student_mentor_agent" box (blue fill) with two small side boxes: "before_model_callback: security" (red accent) and "after_model_callback: logging" (green accent). Tool box inside: "start_project_planning()"
  ↓ "ctx.run_node()" arrow
Row 4 — "hackcrib_workflow" large container box (dark blue border). Inside:
  - "security_checkpoint" (red left-border) → branches: "unsafe → security_error_node (red)" and "safe → orchestrator_agent (blue)"
  - "orchestrator_agent" (blue fill) with four sub-agent boxes to the right:
    - "hackathon_intelligence_agent" (cyan left border)
    - "tech_stack_advisor_agent" (cyan) + two orange MCP tool chips: "search_tech_docs" "discover_apis"
    - "project_planning_agent" (cyan) + one orange MCP tool chip: "validate_dependencies"
    - "documentation_agent" (cyan)
  - "human_approval_node" (purple fill) → "approve → final_output (green)" and "refine → back arrow to orchestrator"
  - "final_output" (green fill)

Bottom-right corner: small legend box with color key:
  Blue = ADK LlmAgent
  Purple = HITL / RequestInput
  Red = Security
  Orange = MCP Tools
  Green = Output / Success
  Cyan = Specialist Agents

No clip art. No people. No stock photos. Technical diagram style only.
```
