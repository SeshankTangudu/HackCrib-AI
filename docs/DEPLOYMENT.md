# HackCrib AI — Deployment Guide

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Local Development](#2-local-development)
3. [Environment Variables](#3-environment-variables)
4. [Docker](#4-docker)
5. [Google Cloud Run](#5-google-cloud-run)
6. [Agent Runtime (agents-cli)](#6-agent-runtime)
7. [Health Checks](#7-health-checks)
8. [Production Considerations](#8-production-considerations)

---

## 1. Prerequisites

| Tool | Version | Install |
| :--- | :--- | :--- |
| Python | ≥ 3.11, < 3.14 | [python.org](https://www.python.org/downloads/) |
| uv | Latest | `pip install uv` or [docs](https://docs.astral.sh/uv/getting-started/installation/) |
| Google AI Studio API key | — | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| Docker | ≥ 24 | [docs.docker.com](https://docs.docker.com/get-docker/) *(Cloud Run only)* |
| Google Cloud SDK | Latest | [cloud.google.com/sdk](https://cloud.google.com/sdk/docs/install) *(Cloud Run only)* |

---

## 2. Local Development

### Step 1 — Clone and configure

```bash
git clone https://github.com/SeshankTangudu/HackCrib-AI
cd HackCrib-AI

# Copy the environment template and fill in your API key
cp .env.example .env
# Open .env and set GOOGLE_API_KEY
```

### Step 2 — Install dependencies

```bash
# Using uv (recommended)
uv sync

# Or using make
make install
```

### Step 3 — Run the ADK Playground

```bash
# Interactive Playground with hot-reload
uv run adk web app --host 127.0.0.1 --port 18081

# Or via make
make playground
```

Open [http://localhost:18081](http://localhost:18081) in your browser. Select the `app` agent.

### Step 4 — Run the raw FastAPI server (optional)

```bash
# Use this for API testing or A2A protocol testing
uv run uvicorn app.fast_api_app:app --host 127.0.0.1 --port 8000

# Or via make
make run
```

---

## 3. Environment Variables

| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `GOOGLE_API_KEY` | ✅ | — | Google AI Studio API key |
| `GOOGLE_GENAI_USE_VERTEXAI` | ✅ | `False` | `False` = use Gemini API; `True` = Vertex AI |
| `GEMINI_MODEL` | ✅ | `gemini-2.5-flash-lite` | Model identifier |
| `ALLOW_ORIGINS` | ❌ | *(same-origin)* | Comma-separated CORS origins |

### Model selection guidance

| Tier | Recommended model | RPM | Daily limit |
| :--- | :--- | :---: | :---: |
| Free (development) | `gemini-2.5-flash-lite` | 30 | 1,500 |
| Free (testing) | `gemini-2.5-flash` | 5 | 20 |
| Paid (production) | `gemini-2.5-flash` | 1,000+ | Unlimited |

> **Note**: HackCrib AI's rate limiter enforces a 12-second minimum interval between API calls. For production with a paid key, this is the only throttle. For free-tier, the 20 requests/day limit is the binding constraint for a full workflow run (~8–12 Gemini calls).

---

## 4. Docker

### Build

```bash
docker build -t hackcrib-ai:latest .
```

### Run locally

```bash
docker run --rm \
  -p 8080:8080 \
  -e GOOGLE_API_KEY=your-key-here \
  -e GOOGLE_GENAI_USE_VERTEXAI=False \
  -e GEMINI_MODEL=gemini-2.5-flash-lite \
  hackcrib-ai:latest
```

The server will be available at `http://localhost:8080`.

### Build with version metadata

```bash
docker build \
  --build-arg COMMIT_SHA=$(git rev-parse --short HEAD) \
  --build-arg AGENT_VERSION=1.0.0 \
  -t hackcrib-ai:1.0.0 .
```

---

## 5. Google Cloud Run

### Prerequisites

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud services enable run.googleapis.com artifactregistry.googleapis.com
```

### Push to Artifact Registry

```bash
# Create repository (once)
gcloud artifacts repositories create hackcrib-ai \
  --repository-format=docker \
  --location=us-east1

# Authenticate Docker
gcloud auth configure-docker us-east1-docker.pkg.dev

# Build and push
IMAGE="us-east1-docker.pkg.dev/YOUR_PROJECT_ID/hackcrib-ai/app:latest"
docker build -t $IMAGE .
docker push $IMAGE
```

### Deploy to Cloud Run

```bash
gcloud run deploy hackcrib-ai \
  --image $IMAGE \
  --region us-east1 \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=False,GEMINI_MODEL=gemini-2.5-flash-lite" \
  --set-secrets "GOOGLE_API_KEY=GOOGLE_API_KEY:latest" \
  --port 8080 \
  --memory 512Mi \
  --cpu 1 \
  --min-instances 0 \
  --max-instances 3
```

> **Security tip**: Store `GOOGLE_API_KEY` in Google Secret Manager rather than plain env vars:
> ```bash
> echo -n "your-api-key" | gcloud secrets create GOOGLE_API_KEY --data-file=-
> ```

---

## 6. Agent Runtime

The project is pre-configured for [Google Agent Runtime](https://cloud.google.com/agent-runtime) via `agents-cli`.

```bash
# One-time setup
uv tool install google-agents-cli
uvx google-agents-cli setup

# Install dependencies
agents-cli install

# Deploy
gcloud config set project YOUR_PROJECT_ID
agents-cli deploy
```

The deployment target is set to `agent_runtime` in `agents-cli-manifest.yaml`.

---

## 7. Health Checks

| Endpoint | Method | Expected response |
| :--- | :---: | :--- |
| `/a2a/app/.well-known/agent-card.json` | GET | `200 OK` + JSON agent card |
| `/apps/app/users/{user_id}/sessions` | POST | `200 OK` + session object |

Quick health check:

```bash
# Local
curl http://localhost:18081/a2a/app/.well-known/agent-card.json

# Cloud Run
curl https://YOUR_SERVICE_URL/a2a/app/.well-known/agent-card.json
```

---

## 8. Production Considerations

### API key quota
- Free-tier keys are limited to **20 requests/day** for `gemini-2.5-flash`. One full workflow run consumes ~8–12 requests.
- For production, use a **paid API key** or Vertex AI credentials — remove the 12s rate limiter interval or make it configurable via an env var.

### Session storage
- By default, ADK uses an in-memory session store that resets on server restart.
- For persistent sessions, configure a Firestore or Cloud SQL session service in `fast_api_app.py`.

### Scaling
- The `McpToolset` subprocess model (one MCP server subprocess per request) does not scale horizontally without additional orchestration.
- For high-concurrency production, consider replacing `StdioConnectionParams` with an HTTP-based MCP transport.

### Logging
- The server emits structured logs via Google Cloud Logging when running on GCP (automatic detection in `fast_api_app.py`).
- Locally, logs go to stdout via Python's `logging` module.

### CORS
- Set `ALLOW_ORIGINS=https://your-frontend.example.com` in production to restrict cross-origin requests.
