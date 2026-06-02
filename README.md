# Cognitive Operating System (COS)

COS is a local-first multi-agent orchestration demo. It combines a FastAPI backend, a React/Vite dashboard, agent lifecycle primitives, memory-system adapters, task bidding, consensus, project tracking, and configurable LLM providers.

The default local setup uses Ollama with `gemma4:latest`. Hosted OpenAI-compatible APIs can be used by changing environment variables.

## What You Get

- Multi-agent ecology: Planner, Coder, Critic, Observer, and learning hooks.
- Runtime dashboard: provider health, memory status, agent trust, learning notes, project progress, and live cognition events.
- Local LLM support: Ollama through `/api/generate` and `/api/chat`.
- Hosted API support: OpenAI-compatible `/chat/completions` providers.
- Validation scripts for Phase 1, Phase 2, and end-to-end workflows.
- GitHub-ready ignore rules for local environments, build output, caches, and secrets.

## Requirements

- Python 3.12 or newer
- Node.js 20 or newer
- Ollama running locally
- `gemma4:latest` pulled in Ollama, or any model name set in `.env`

## Quick Start

```powershell
git clone <your-repo-url>
cd COS

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

cd ui
npm install
cd ..
```

Copy the example environment:

```powershell
Copy-Item .env.example .env
```

For the default local model:

```powershell
ollama serve
ollama pull gemma4:latest
```

Run the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn core.main:app --host 127.0.0.1 --port 8080 --reload
```

Run the dashboard in another terminal:

```powershell
cd ui
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

## LLM Configuration

Default local Ollama configuration:

```env
COS_LLM_PROVIDER=ollama
COS_LLM_MODEL=gemma4:latest
COS_LLM_BASE_URL=http://localhost:11434
COS_LLM_TIMEOUT=60
```

Hosted OpenAI-compatible configuration:

```env
COS_LLM_PROVIDER=openai
COS_LLM_MODEL=gpt-4.1-mini
COS_LLM_BASE_URL=https://api.openai.com/v1
COS_LLM_API_KEY=replace-me
```

## API Endpoints

- `GET /health` checks backend and LLM provider health.
- `GET /api/ai/provider` returns active provider details.
- `POST /api/ai/generate` generates text with the configured provider.
- `GET /api/runtime/status` returns dashboard runtime state.
- `WS /ws/v1/stream/{stream_id}` accepts intent messages and returns cognition events.

Example:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8080/api/ai/generate `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"prompt":"Say COS_OK in one sentence.","max_tokens":40}'
```

## Validation

```powershell
.\.venv\Scripts\python.exe validate_phase1.py
.\.venv\Scripts\python.exe validate_phase2.py
.\.venv\Scripts\python.exe validate_phase2_integration.py

cd ui
npm run lint
npm run build
```

## Project Layout

```text
agents/        Agent base classes, worker agents, learning, trust, profiles
core/          FastAPI app, LLM providers, orchestration, scheduler, projects
memory/        Working, episodic, semantic memory adapters
sandbox/       Isolated execution runtime scaffolding
tests/         Smoke and phase tests
ui/            React/Vite dashboard
examples/      Integration examples
```

## Release Notes

Do not commit `.env`, `.venv`, `ui/node_modules`, `ui/dist`, or Python cache folders. They are ignored by default.
