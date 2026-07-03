# HackCrib AI — API Reference

> Base URL (local): `http://127.0.0.1:18081` (Playground) or `http://127.0.0.1:8000` (raw FastAPI)

---

## Table of Contents

1. [Agent Endpoints (ADK)](#1-agent-endpoints-adk)
2. [Session Management](#2-session-management)
3. [A2A Protocol](#3-a2a-protocol)
4. [Feedback](#4-feedback)
5. [Interrupt Resume (HITL)](#5-interrupt-resume-hitl)
6. [SSE Event Schema](#6-sse-event-schema)

---

## 1. Agent Endpoints (ADK)

### Run Agent (Streaming SSE)

```
POST /run_sse
```

Runs the agent and streams events as [Server-Sent Events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events).

**Request body**:

```json
{
  "app_name": "app",
  "user_id": "string",
  "session_id": "string",
  "new_message": {
    "role": "user",
    "parts": [{"text": "string"}]
  },
  "streaming": true
}
```

**Response**: `text/event-stream`

Each event is a JSON object prefixed with `data: `:

```
data: {"invocation_id": "...", "author": "student_mentor_agent", "content": {...}}
data: {"invocation_id": "...", "author": "orchestrator_agent", "content": {...}}
data: [DONE]
```

**Example**:

```bash
curl -X POST http://127.0.0.1:8000/run_sse \
  -H "Content-Type: application/json" \
  -N \
  --data '{
    "app_name": "app",
    "user_id": "demo-user",
    "session_id": "abc123",
    "new_message": {"role": "user", "parts": [{"text": "Hello, I want to plan a hackathon project"}]},
    "streaming": true
  }'
```

---

### Run Agent (Non-streaming)

```
POST /run
```

Same request body as `/run_sse`. Returns all events in a single JSON array.

```bash
curl -X POST http://127.0.0.1:8000/run \
  -H "Content-Type: application/json" \
  --data '{
    "app_name": "app",
    "user_id": "demo-user",
    "session_id": "abc123",
    "new_message": {"role": "user", "parts": [{"text": "Hello"}]},
    "streaming": false
  }'
```

---

## 2. Session Management

### Create Session

```
POST /apps/{app_name}/users/{user_id}/sessions
```

**Request body**:

```json
{
  "state": {}
}
```

**Response**:

```json
{
  "id": "session-uuid",
  "app_name": "app",
  "user_id": "demo-user",
  "state": {},
  "events": []
}
```

**Example**:

```bash
curl -X POST http://127.0.0.1:8000/apps/app/users/demo-user/sessions \
  -H "Content-Type: application/json" \
  --data '{"state": {}}'
```

---

### List Sessions

```
GET /apps/{app_name}/users/{user_id}/sessions
```

**Example**:

```bash
curl http://127.0.0.1:8000/apps/app/users/demo-user/sessions
```

---

### Get Session

```
GET /apps/{app_name}/users/{user_id}/sessions/{session_id}
```

Returns the full session object including all events.

---

### Delete Session

```
DELETE /apps/{app_name}/users/{user_id}/sessions/{session_id}
```

---

## 3. A2A Protocol

HackCrib AI supports the [Agent-to-Agent (A2A) protocol](https://a2a-protocol.org/).

### Agent Card

```
GET /a2a/app/.well-known/agent-card.json
```

Returns the agent card describing capabilities, skills, and protocol version.

**Example response**:

```json
{
  "name": "student_mentor_agent",
  "description": "AI-powered hackathon project planning assistant...",
  "url": "http://127.0.0.1:8000/a2a/app",
  "version": "1.0.0",
  "skills": [
    {
      "id": "hackathon_planning",
      "name": "Hackathon Project Planning",
      "description": "Generate complete project plans for hackathons"
    }
  ],
  "defaultInputModes": ["text"],
  "defaultOutputModes": ["text"]
}
```

### A2A Task

```
POST /a2a/app
```

Follows the A2A protocol message schema. Use the [A2A Inspector](https://github.com/a2aproject/a2a-inspector) for interactive testing.

---

## 4. Feedback

```
POST /apps/{app_name}/users/{user_id}/sessions/{session_id}/feedback
```

Submit user feedback for a completed session.

**Request body**:

```json
{
  "invocation_id": "string",
  "score": 5,
  "text": "Great planning output!"
}
```

---

## 5. Interrupt Resume (HITL)

When `human_approval_node` pauses the workflow, the SSE stream contains an interrupt event. To resume, send the next message in the same session:

### Workflow

1. **Detect interrupt**: The SSE stream includes an event with a `RequestInput` function call (`adk_request_input`).
2. **Display prompt**: The event's `message` field contains the plan for the user to review.
3. **Resume**: Send another `POST /run_sse` with the same `session_id` and the user's decision.

**Resume example — Approve**:

```bash
curl -X POST http://127.0.0.1:8000/run_sse \
  -H "Content-Type: application/json" \
  -N \
  --data '{
    "app_name": "app",
    "user_id": "demo-user",
    "session_id": "abc123",
    "new_message": {"role": "user", "parts": [{"text": "approve"}]},
    "streaming": true
  }'
```

**Resume example — Request refinement**:

```bash
# The workflow routes to orchestrator_agent again with the feedback
--data '{
    ...
    "new_message": {"role": "user", "parts": [{"text": "Please use React instead of Vue and add a WebSocket milestone"}]},
    ...
  }'
```

---

## 6. SSE Event Schema

Each `data:` line is a JSON object with the following shape:

```typescript
interface Event {
  // Event identity
  invocation_id: string;        // Unique per agent invocation
  id: string;                   // Unique per event
  author: string;               // Agent name that produced this event
  timestamp: number;            // Unix timestamp (float)

  // Content
  content?: {
    role: "model" | "user";
    parts: Array<{
      text?: string;
      function_call?: { name: string; args: object; id: string };
      function_response?: { name: string; response: object; id: string };
    }>;
  };

  // HITL interrupt (human_approval_node)
  interrupt_id?: string;        // Present when workflow is paused
  message?: string;             // The prompt shown to the user

  // State changes
  actions?: {
    state_delta?: Record<string, any>;
  };
}
```

### Common event authors

| `author` | What it means |
| :--- | :--- |
| `student_mentor_agent` | Root conversational agent |
| `orchestrator_agent` | Planning coordinator |
| `hackathon_intelligence_agent` | Hackathon analysis sub-agent |
| `tech_stack_advisor_agent` | Tech stack sub-agent |
| `project_planning_agent` | Sprint planning sub-agent |
| `documentation_agent` | Docs sub-agent |
| `user` | User input or tool response |
