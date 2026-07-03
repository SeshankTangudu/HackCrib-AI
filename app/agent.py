# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import re
import asyncio
from pydantic import BaseModel, Field

import logging
from typing import Union, Any
from google.adk.agents import LlmAgent
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.workflow import Workflow, node, START
from google.adk.events.event import Event
from google.adk.events import RequestInput
from google.adk.tools import AgentTool
from google.adk.agents.context import Context
from google.genai import types

logger = logging.getLogger(__name__)

# Patch AgentCardBuilder to support callable instructions
try:
    import google.adk.a2a.utils.agent_card_builder as acb
    
    original_replace_pronouns = acb._replace_pronouns
    original_extract_examples = acb._extract_examples_from_instruction

    def patched_replace_pronouns(text):
        if callable(text):
            try:
                class DummyContext:
                    state = {}
                text = text(DummyContext())
            except Exception:
                text = "Dynamic instructions."
        if not isinstance(text, str):
            text = str(text)
        return original_replace_pronouns(text)

    def patched_extract_examples(instruction):
        if callable(instruction):
            try:
                class DummyContext:
                    state = {}
                instruction = instruction(DummyContext())
            except Exception:
                return None
        if not isinstance(instruction, str):
            return None
        return original_extract_examples(instruction)

    acb._replace_pronouns = patched_replace_pronouns
    acb._extract_examples_from_instruction = patched_extract_examples
except Exception as e:
    logger.warning(f"Failed to patch AgentCardBuilder: {e}")

from app.config import config

# ==========================================
# 1. Schemas & Models
# ==========================================

class HackCribInput(BaseModel):
    hackathon_description: str = Field(..., description="Details and context about the hackathon.")
    problem_statement: str = Field(..., description="The specific challenge or problem statement to address.")
    skills_profile: str = Field(..., description="Skills and experience of the team members.")
    team_size: int = Field(default=1, description="Number of members in the team (1-10).")
    available_hours: int = Field(default=36, description="Total development hours available (24-72).")
    preferred_technologies: str = Field(default="", description="Technologies the team prefers or is required to use.")
    user_feedback: str = Field(default="", description="Refinement feedback from the user during HITL loops.")

class ProjectPlanOutput(BaseModel):
    project_name: str = Field(..., description="Creative and relevant project name.")
    project_ideas: list[str] = Field(..., description="Top 3 ranked project ideas with brief descriptions.")
    selected_idea_details: str = Field(..., description="Detailed description of the selected idea and how it fits the hackathon criteria.")
    tech_stack: list[str] = Field(..., description="Frameworks, libraries, APIs, and services recommended.")
    roadmap: list[str] = Field(..., description="Milestones and sprints mapped to the available development time.")
    sprint_checkpoints: list[str] = Field(..., description="Specific, measurable checkpoints for team syncs.")
    task_allocation: list[str] = Field(..., description="Role-based task assignments matching user skills.")
    status: str = Field(..., description="Current status of the plan (e.g., 'Draft', 'Approved').")

class StudentProfile(BaseModel):
    experience_level: str | None = Field(None, description="Experience level (e.g., beginner, intermediate, advanced).")
    programming_languages: list[str] = Field(default_factory=list, description="Programming languages the student knows or is learning.")
    frameworks: list[str] = Field(default_factory=list, description="Web/software frameworks they have experience with.")
    ai_ml_knowledge: str | None = Field(None, description="Knowledge level of AI/ML concepts and tools.")
    preferred_domains: list[str] = Field(default_factory=list, description="Hackathon domains or categories they are interested in.")
    career_goals: str | None = Field(None, description="Long-term career goals.")
    learning_goals: str | None = Field(None, description="What the student wants to learn during this hackathon.")
    preferred_technologies: list[str] = Field(default_factory=list, description="Technologies they prefer using.")
    strengths: list[str] = Field(default_factory=list, description="Key technical or soft skill strengths.")
    areas_guidance_needed: list[str] = Field(default_factory=list, description="Topics or tasks where they need the most mentorship.")

class MentorAgentOutput(BaseModel):
    chat_response: str = Field(
        ...,
        description="Conversational response to the student: greeting them, answering questions, recommending domains, explaining concepts, or asking for the next missing detail."
    )
    hackathon_description: str | None = Field(None, description="Extracted hackathon details, if mentioned.")
    problem_statement: str | None = Field(None, description="Extracted problem statement, if mentioned.")
    skills_profile: str | None = Field(None, description="Extracted team skills or experience profile, if mentioned.")
    team_size: int | None = Field(None, description="Extracted team size (1-10), if mentioned.")
    available_hours: int | None = Field(None, description="Extracted available development hours (24-72), if mentioned.")
    preferred_technologies: str | None = Field(None, description="Extracted preferred technologies, if mentioned.")
    ready_to_plan: bool = Field(
        default=False,
        description="Set to True only if enough context (description, problem, and skills) is collected to generate a structured project plan."
    )
    student_profile_updates: StudentProfile | None = Field(
        None,
        description="Incremental updates or new details learned about the student's profile during this turn."
    )

class HackCribState(BaseModel):
    hackathon_description: str = ""
    problem_statement: str = ""
    skills_profile: str = ""
    team_size: int = 1
    available_hours: int = 36
    preferred_technologies: str = ""
    orchestrator_feedback: str = ""
    project_plan: dict = {}
    refinement_count: int = 0
    approved: bool = False
    ready_to_plan: bool = False
    student_profile: StudentProfile = Field(default_factory=StudentProfile)
    mentor_output: Any = None

# ==========================================
# 2. Specialized Sub-Agents
# ==========================================

gemini_model = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=3),
)

class RateLimiter:
    def __init__(self, min_interval: float = 12.0):
        self.min_interval = min_interval
        self._lock = None
        self.last_request_time = 0.0

    @property
    def lock(self):
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    async def acquire(self):
        async with self.lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self.last_request_time
            wait_time = self.min_interval - elapsed
            if wait_time > 0:
                logger.info(f"[RateLimiter] Sleeping for {wait_time:.2f}s to stay under Gemini free tier RPM limit...")
                await asyncio.sleep(wait_time)
            self.last_request_time = asyncio.get_event_loop().time()

rate_limiter = RateLimiter(min_interval=12.0)

# Patch generate_content_async on the Gemini class itself
original_generate_content_async = Gemini.generate_content_async

async def wrapped_generate_content_async(self, *args, **kwargs):
    await rate_limiter.acquire()
    async for event in original_generate_content_async(self, *args, **kwargs):
        yield event

Gemini.generate_content_async = wrapped_generate_content_async

def get_mentor_instruction(ctx: Any) -> str:
    profile_dict = ctx.state.get("student_profile")
    if profile_dict is None:
        profile = StudentProfile()
    elif isinstance(profile_dict, dict):
        profile = StudentProfile(**profile_dict)
    else:
        profile = profile_dict

    profile_summary = (
        f"Student Profile:\n"
        f"  - Experience Level: {profile.experience_level or 'Not yet known'}\n"
        f"  - Programming Languages: {', '.join(profile.programming_languages) if profile.programming_languages else 'None mentioned yet'}\n"
        f"  - Frameworks: {', '.join(profile.frameworks) if profile.frameworks else 'None mentioned yet'}\n"
        f"  - AI/ML Knowledge: {profile.ai_ml_knowledge or 'Not yet known'}\n"
        f"  - Preferred Domains: {', '.join(profile.preferred_domains) if profile.preferred_domains else 'None mentioned yet'}\n"
        f"  - Career Goals: {profile.career_goals or 'None mentioned yet'}\n"
        f"  - Learning Goals: {profile.learning_goals or 'None mentioned yet'}\n"
        f"  - Preferred Technologies: {', '.join(profile.preferred_technologies) if profile.preferred_technologies else 'None mentioned yet'}\n"
        f"  - Strengths: {', '.join(profile.strengths) if profile.strengths else 'None mentioned yet'}\n"
        f"  - Areas Guidance Needed: {', '.join(profile.areas_guidance_needed) if profile.areas_guidance_needed else 'None mentioned yet'}\n"
    )
    
    project_summary = (
        f"Collected Project Details:\n"
        f"  - Hackathon Description: {ctx.state.get('hackathon_description') or 'Not gathered'}\n"
        f"  - Problem Statement: {ctx.state.get('problem_statement') or 'Not gathered'}\n"
        f"  - Skills Profile: {ctx.state.get('skills_profile') or 'Not gathered'}\n"
        f"  - Team Size: {ctx.state.get('team_size', 1)}\n"
        f"  - Available Hours: {ctx.state.get('available_hours', 36)}\n"
        f"  - Preferred Technologies: {ctx.state.get('preferred_technologies') or 'Not gathered'}\n"
    )

    prompt = (
        "You are the HackCrib AI Student Mentor Agent, a friendly, encouraging, and experienced hackathon mentor.\n"
        "Your goal is to guide students in conceptualizing and planning their hackathon project, and build a profile of them.\n\n"
        "Your behavior:\n"
        "1. Greet users naturally and have casual/supportive conversations about hackathons.\n"
        "2. Answer general technical, ideation, and hackathon questions naturally.\n"
        "3. Explain concepts when asked and suggest domains or ideas.\n"
        "4. Collect project information progressively (e.g. asking for one detail at a time in conversation).\n"
        "5. Adapt your explanations and follow-up questions to the student's experience level and learning goals.\n\n"
        "Here is the persistent state of the conversation so far:\n"
        f"{profile_summary}\n"
        f"{project_summary}\n"
        "IMPORTANT RULES:\n"
        "- Do not ask for details that are already present in the persistent state above.\n"
        "- Ask only one follow-up question at a time to avoid overwhelming the student.\n"
        "- Once you have gathered sufficient information (specifically, hackathon description, problem statement, and skills profile), "
        "call the `start_project_planning` tool to begin planning the project. Do not call this tool until you have gathered all these details.\n"
        "- The `student_profile_updates` field will be extracted from your conversation in the background; you do not need to generate any JSON output yourself. "
        "Just chat naturally and answer questions."
    )
    return prompt

# student_mentor_agent is declared downstream after the workflow definition

hackathon_intelligence_agent = LlmAgent(
    name="hackathon_intelligence_agent",
    model=gemini_model,
    instruction=(
        "You are the Hackathon Intelligence Agent. Analyze the provided hackathon "
        "description, deadlines, guidelines, and sponsor tracks. Extract all "
        "must-have criteria, scoring rubrics, and submission requirements."
    )
)

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
import sys
import os

# Dynamic resolution of mcp_server.py path
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_server_path = os.path.join(current_dir, "mcp_server.py")

# Create StdioConnectionParams for local MCP server
mcp_connection = StdioConnectionParams(
    server_params=StdioServerParameters(
        command=sys.executable,
        args=[mcp_server_path],
    )
)

# Instantiate the tools for our agents
tech_stack_mcp_toolset = McpToolset(
    connection_params=mcp_connection,
    tool_filter=["search_tech_docs", "discover_apis"],
)

planner_mcp_toolset = McpToolset(
    connection_params=mcp_connection,
    tool_filter=["validate_dependencies"],
)

tech_stack_advisor_agent = LlmAgent(
    name="tech_stack_advisor_agent",
    model=gemini_model,
    instruction=(
        "You are the Tech Stack Advisor Agent. Based on the hackathon constraints, "
        "available hours, and team skills, recommend a modern, robust tech stack "
        "(languages, frameworks, hosting, and key external APIs). Use your MCP tools "
        "to search tech docs and discover relevant developer APIs."
    ),
    tools=[tech_stack_mcp_toolset],
)

project_planning_agent = LlmAgent(
    name="project_planning_agent",
    model=gemini_model,
    instruction=(
        "You are the Project Planning Agent. Design a highly focused development "
        "roadmap, milestone sprints (e.g., hours 0-12, 12-24, 24-36), and assign "
        "tasks to roles based on team size and member skillsets. Use your MCP tools "
        "to validate the dependencies proposed for the tech stack."
    ),
    tools=[planner_mcp_toolset],
)

documentation_agent = LlmAgent(
    name="documentation_agent",
    model=gemini_model,
    instruction=(
        "You are the Documentation & Submission Agent. Generate structured guidelines "
        "for the project submission, including README content structure, presentation "
        "outline checkpoints, and final submission checklists."
    )
)

# ==========================================
# 3. Orchestrator Agent
# ==========================================

orchestrator_agent = LlmAgent(
    name="orchestrator_agent",
    model=gemini_model,
    instruction=(
        "You are the HackCrib AI Orchestrator. Your role is to guide the user in "
        "planning their hackathon project. You coordinate 4 specialized sub-agents: "
        "hackathon_intelligence_agent, tech_stack_advisor_agent, project_planning_agent, "
        "and documentation_agent.\n\n"
        "Analyze the input information (or subsequent user feedback). Delegate sub-tasks "
        "to the specialized agents using your tools. Combine their insights to produce "
        "a comprehensive, high-quality, structured project plan meeting all user constraints."
    ),
    tools=[
        AgentTool(hackathon_intelligence_agent),
        AgentTool(tech_stack_advisor_agent),
        AgentTool(project_planning_agent),
        AgentTool(documentation_agent),
    ],
    output_schema=ProjectPlanOutput,
    output_key="project_plan",
)

# ==========================================
# 4. Workflow Nodes
# ==========================================

def security_checkpoint(ctx: Context, node_input: Union[str, types.Content, HackCribInput]) -> Event:
    """Validates inputs, scrubs PII, and flags prompt injections on raw text/inputs."""
    # Convert node_input to raw text string for security checks
    text_to_check = ""
    if isinstance(node_input, str):
        text_to_check = node_input
    elif hasattr(node_input, "parts") and node_input.parts:
        text_to_check = "".join(part.text for part in node_input.parts if part.text)
    elif isinstance(node_input, HackCribInput):
        text_to_check = f"{node_input.hackathon_description} {node_input.problem_statement} {node_input.preferred_technologies}"
    else:
        text_to_check = str(node_input)

    audit_log = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "session_id": ctx.session.id,
        "action": "security_validation",
        "severity": "INFO",
        "details": {}
    }

    # Rule 1: Prompt injection keyword detection
    injection_keywords = ["ignore previous instructions", "system prompt", "override instructions", "you are now a"]
    for kw in injection_keywords:
        if kw in text_to_check.lower():
            audit_log["severity"] = "CRITICAL"
            audit_log["details"]["error"] = f"Prompt injection keyword detected: '{kw}'"
            print(f"AUDIT_LOG: {audit_log}")
            return Event(
                output="Security Alert: Potential prompt injection attempt detected.",
                route="unsafe"
            )

    # Rule 2: PII scrubbing
    email_regex = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    scrubbed_text = re.sub(email_regex, "[REDACTED_EMAIL]", text_to_check)
    
    api_key_regex = r'(?:key|token|secret|passwd|password)[a-zA-Z0-9_:\-=\s]{10,50}'
    scrubbed_text = re.sub(api_key_regex, "[REDACTED_SECRET]", scrubbed_text, flags=re.IGNORECASE)

    audit_log["details"]["status"] = "Passed all checks"
    print(f"AUDIT_LOG: {audit_log}")

    return Event(
        output=scrubbed_text,
        route="safe"
    )

def security_error_node(node_input: str):
    """Renders security errors and ends execution."""
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=f"⚠️ **Security Exception:** {node_input}")]))
    yield Event(output=node_input)

async def human_approval_node(ctx: Context, node_input: dict):
    """HITL node prompting the user to approve or refine the plan."""
    if ctx.resume_inputs:
        decision = next(iter(ctx.resume_inputs.values()), "").strip().lower()
        if "approve" in decision:
            yield Event(
                output=node_input,
                route="approve",
                state={"approved": True}
            )
            return
        else:
            # Reroute to refine path
            refinement_count = ctx.state.get("refinement_count", 0) + 1
            yield Event(
                output=f"User requested refinement: {decision}",
                route="refine",
                state={
                    "refinement_count": refinement_count,
                    "orchestrator_feedback": decision
                }
            )
            return

    # Format the draft plan beautifully for human review
    message = (
        f"### 📋 HackCrib AI - Draft Project Plan Generated!\n\n"
        f"**Project Name Proposal:** {node_input.get('project_name')}\n\n"
        f"**Top Ideas:**\n" + "\n".join([f"- {idea}" for idea in node_input.get('project_ideas', [])]) + "\n\n"
        f"**Selected Architecture/Idea Details:**\n{node_input.get('selected_idea_details')}\n\n"
        f"**Recommended Tech Stack:** {', '.join(node_input.get('tech_stack', []))}\n\n"
        f"**Milestones:**\n" + "\n".join([f"- {step}" for step in node_input.get('roadmap', [])]) + "\n\n"
        f"Do you approve this draft? (Reply with **'approve'** to finalize, or describe your desired changes/refinements)"
    )
    yield RequestInput(
        message=message
    )

def final_output(node_input: dict):
    """Renders the final approved project plan."""
    message = (
        f"🎉 **Hackathon Project Plan Approved!**\n\n"
        f"Here is your final planning space for **{node_input.get('project_name')}**:\n\n"
        f"### 💡 Evaluated Ideas\n"
        + "\n".join([f"- {idea}" for idea in node_input.get('project_ideas', [])]) + "\n\n"
        f"### ⚙️ Selected Implementation Details\n"
        f"{node_input.get('selected_idea_details')}\n\n"
        f"### 🛠️ Recommended Technology Stack\n"
        f"{', '.join(node_input.get('tech_stack', []))}\n\n"
        f"### 📅 Development Roadmap\n"
        + "\n".join([f"- {step}" for step in node_input.get('roadmap', [])]) + "\n\n"
        f"### 🏆 Sprint Checkpoints\n"
        + "\n".join([f"- {cp}" for cp in node_input.get('sprint_checkpoints', [])]) + "\n\n"
        f"### 👥 Team Task Allocation\n"
        + "\n".join([f"- {alloc}" for alloc in node_input.get('task_allocation', [])]) + "\n\n"
        f"Good luck with your build! 🚀"
    )
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=message)]))
    yield Event(output=node_input)
def mentor_decision_node(ctx: Context, node_input: MentorAgentOutput) -> Event:
    # Not used, but kept for backward compatibility if imported elsewhere
    pass

# ==========================================
# 5. Workflow Definition (Planning and Approval phase)
# ==========================================

planning_edges = [
    (START, security_checkpoint),
    (security_checkpoint, {"unsafe": security_error_node, "safe": orchestrator_agent}),
    (orchestrator_agent, human_approval_node),
    (human_approval_node, {"refine": orchestrator_agent, "approve": final_output}),
]

hackcrib_workflow = Workflow(
    name="hackcrib_workflow",
    edges=planning_edges,
    input_schema=Union[HackCribState, HackCribInput, str],
    output_schema=ProjectPlanOutput,
    state_schema=HackCribState,
)

# ==========================================
# 6. Tool Definition
# ==========================================

async def start_project_planning(ctx: Context) -> str:
    """Call this tool once you have collected enough information from the student to start planning the project.
    This tool will execute the project planning agent and workflow to generate the structured project plan.
    """
    # Get conversational text messages to construct context for extraction
    messages = []
    for event in ctx.session.events:
        if event.content and event.content.parts:
            # We want both user and model turns
            messages.append(event.content)

    # Call Gemini structured extraction using MentorAgentOutput schema
    extraction_prompt = (
        "Analyze the conversation history above between the student and the mentor. "
        "Extract any incremental updates to the student's profile and any project-specific details.\n"
        "If the user has provided enough information to start planning (hackathon description, problem statement, "
        "and skills profile), set ready_to_plan to True. Otherwise, set it to False."
    )

    try:
        await rate_limiter.acquire()
        extraction_response = await gemini_model.api_client.aio.models.generate_content(
            model=gemini_model.model,
            contents=messages + [types.Content(role="user", parts=[types.Part.from_text(text=extraction_prompt)])],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=MentorAgentOutput,
            )
        )
        
        json_text = extraction_response.text
        if json_text:
            node_input = MentorAgentOutput.model_validate_json(json_text)
            
            # Merge project-specific fields into state
            for field in ["hackathon_description", "problem_statement", "skills_profile", "team_size", "available_hours", "preferred_technologies"]:
                new_val = getattr(node_input, field)
                if new_val is not None:
                    ctx.state[field] = new_val

            # Merge Student Profile
            profile_dict = ctx.state.get("student_profile")
            if profile_dict is None:
                profile = StudentProfile()
            elif isinstance(profile_dict, dict):
                profile = StudentProfile(**profile_dict)
            else:
                profile = profile_dict

            if node_input.student_profile_updates:
                updates = node_input.student_profile_updates
                for field in ["experience_level", "ai_ml_knowledge", "career_goals", "learning_goals"]:
                    val = getattr(updates, field)
                    if val is not None:
                        setattr(profile, field, val)
                for field in ["programming_languages", "frameworks", "preferred_domains", "preferred_technologies", "strengths", "areas_guidance_needed"]:
                    existing_list = getattr(profile, field)
                    new_items = getattr(updates, field)
                    if new_items:
                        for item in new_items:
                            if item not in existing_list:
                                existing_list.append(item)
                ctx.state["student_profile"] = profile.model_dump(exclude_none=True)

            if node_input.ready_to_plan:
                ctx.state["ready_to_plan"] = True

    except Exception as e:
        logger.error(f"Error in start_project_planning state extraction: {e}")

    # Expose current state as HackCribState directly
    state_data = HackCribState(**ctx.state.to_dict())

    # Run the planning workflow via ADK's NodeRunner
    result = await ctx.run_node(hackcrib_workflow, node_input=state_data)

    return f"Project planning workflow completed! Plan proposal generated: {result}"

# ==========================================
# 7. Callbacks for Root Mentor Agent
# ==========================================

async def before_mentor_model(callback_context: Context, llm_request: LlmRequest) -> LlmResponse | None:
    """Callback run before LLM generation to check security policies (scrubbing/injection)."""
    ctx = callback_context
    request = llm_request
    user_message = ""
    if request.contents:
        last_part = request.contents[-1].parts[-1]
        text = getattr(last_part, 'text', None)
        if text:
            user_message = text

    # Run the existing security validation logic
    security_event = security_checkpoint(ctx, user_message)
    if security_event.actions.route == "unsafe":
        return LlmResponse(
            content=types.Content(
                role='model',
                parts=[types.Part.from_text(text=f"⚠️ **Security Exception:** {security_event.output}")]
            )
        )
    return None

async def after_mentor_model(callback_context: Context, llm_response: LlmResponse) -> LlmResponse | None:
    """Callback run after LLM generation. Focused only on lightweight logging/operations."""
    logger.info("Conversational turn completed successfully.")
    return None

student_mentor_agent = LlmAgent(
    name="student_mentor_agent",
    model=gemini_model,
    instruction=get_mentor_instruction,
    mode="chat",
    state_schema=HackCribState,
    tools=[start_project_planning],
    before_model_callback=before_mentor_model,
    after_model_callback=after_mentor_model,
)

root_agent = student_mentor_agent

app = App(
    name="app",
    root_agent=root_agent,
)
