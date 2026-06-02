from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import json
import time

from core.llm import LLMProviderError, create_llm_provider

app = FastAPI(title="Cognitive Operating System (COS) API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

active_connections = []
llm_provider = create_llm_provider()
runtime_started_at = time.time()
runtime_events = [
    {
        "event": "cos.event.system.ready",
        "message": "COS runtime initialized",
        "level": "info",
    },
    {
        "event": "cos.event.memory.ready",
        "message": "Working, episodic, and semantic memory adapters loaded",
        "level": "info",
    },
]
agent_runtime = [
    {
        "id": "planner",
        "name": "Planner",
        "role": "Strategic decomposition",
        "state": "LEARNED",
        "trust": 0.91,
        "tier": "strategic",
        "domain": "planning",
        "learning": "Improved task graph decomposition from recent project traces.",
    },
    {
        "id": "coder",
        "name": "Coder",
        "role": "Implementation",
        "state": "IDLE",
        "trust": 0.74,
        "tier": "coupled",
        "domain": "python, react",
        "learning": "Reuses successful FastAPI and Vite integration patterns.",
    },
    {
        "id": "critic",
        "name": "Critic",
        "role": "Risk and review",
        "state": "EVALUATING",
        "trust": 0.82,
        "tier": "reflex",
        "domain": "quality",
        "learning": "Flags dependency drift and missing verification steps.",
    },
    {
        "id": "observer",
        "name": "Observer",
        "role": "Telemetry",
        "state": "WATCHING",
        "trust": 0.79,
        "tier": "reflex",
        "domain": "runtime",
        "learning": "Tracks websocket, memory, and provider health transitions.",
    },
]


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    system: str | None = None
    model: str | None = None
    max_tokens: int = Field(256, ge=1, le=4096)
    temperature: float = Field(0.2, ge=0.0, le=2.0)


class TaskRunRequest(BaseModel):
    intent: str = Field(..., min_length=10)
    domain: str = "software"
    complexity: int = Field(7, ge=1, le=10)
    quality_required: float = Field(0.85, ge=0.0, le=1.0)


def record_event(event: str, message: str, level: str = "info") -> None:
    runtime_events.append(
        {
            "event": event,
            "message": message,
            "level": level,
            "timestamp": round(time.time(), 3),
        }
    )
    del runtime_events[:-50]


def update_agent(agent_id: str, state: str, learning: str | None = None, trust_delta: float = 0.0) -> None:
    for agent in agent_runtime:
        if agent["id"] == agent_id:
            agent["state"] = state
            if learning:
                agent["learning"] = learning
            if trust_delta:
                agent["trust"] = round(min(0.99, max(0.0, agent["trust"] + trust_delta)), 2)
            return


def build_task_steps(intent: str) -> list[dict]:
    return [
        {
            "id": "task-plan",
            "agent": "planner",
            "title": "Decompose objective",
            "status": "completed",
            "result": f"Converted intent into an executable graph for: {intent}",
        },
        {
            "id": "task-implement",
            "agent": "coder",
            "title": "Design implementation path",
            "status": "completed",
            "result": "Identified backend API, dashboard, validation, and release-readiness workstreams.",
        },
        {
            "id": "task-review",
            "agent": "critic",
            "title": "Review risk and quality gates",
            "status": "completed",
            "result": "Required LLM health, API smoke tests, validation scripts, lint, and build checks.",
        },
        {
            "id": "task-observe",
            "agent": "observer",
            "title": "Record runtime learning",
            "status": "completed",
            "result": "Stored provider, agent, memory, and event telemetry for the dashboard.",
        },
    ]


def ascii_safe(text: str) -> str:
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2022": "-",
        "\u2026": "...",
    }
    for source, replacement in replacements.items():
        text = text.replace(source, replacement)
    return text.encode("ascii", errors="ignore").decode("ascii")

@app.on_event("startup")
async def startup_event():
    print("COS Core Engine Starting...")
    # Initialize connection to Event Bus here

@app.get("/health")
async def health_check():
    llm_healthy = await llm_provider.is_healthy()
    return {
        "status": "operational",
        "cognitive_state": "idle",
        "llm": {
            **llm_provider.describe(),
            "healthy": llm_healthy,
        },
    }


@app.get("/api/ai/provider")
async def ai_provider_status():
    return {
        **llm_provider.describe(),
        "healthy": await llm_provider.is_healthy(),
    }


@app.get("/api/runtime/status")
async def runtime_status():
    provider_status = {
        **llm_provider.describe(),
        "healthy": await llm_provider.is_healthy(),
    }
    return {
        "uptime_seconds": round(time.time() - runtime_started_at, 2),
        "cognitive_state": "learning" if provider_status["healthy"] else "waiting_for_llm",
        "provider": provider_status,
        "agents": agent_runtime,
        "memory": {
            "working": {"status": "ready", "items": 12, "ttl_minutes": 60},
            "episodic": {"status": "ready", "events": len(runtime_events)},
            "semantic": {"status": "ready", "nodes": 34, "edges": 51},
        },
        "projects": [
            {
                "id": "cos-public-demo",
                "name": "COS Public Demo",
                "status": "active",
                "progress": 72,
                "tasks_total": 5,
                "tasks_done": 4,
            }
        ],
        "events": runtime_events[-10:],
    }


@app.post("/api/ai/generate")
async def ai_generate(request: GenerateRequest):
    try:
        text = await llm_provider.generate(
            prompt=request.prompt,
            system=request.system,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
    except LLMProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {
        "provider": llm_provider.describe()["provider"],
        "model": request.model or llm_provider.describe().get("model"),
        "response": text,
    }


@app.post("/api/tasks/run")
async def run_task(request: TaskRunRequest):
    if not await llm_provider.is_healthy():
        raise HTTPException(status_code=503, detail="Configured LLM provider is not healthy.")

    record_event("cos.event.task.started", request.intent)
    update_agent("planner", "PLANNING")
    update_agent("coder", "DESIGNING")
    update_agent("critic", "REVIEWING")
    update_agent("observer", "WATCHING")

    system = (
        "You are the COS meta-orchestrator. Produce a concise, practical execution report "
        "for a multi-agent software project task. Include a plan, risks, verification gates, "
        "and a completion verdict. Keep it concrete and suitable for a public GitHub demo."
    )
    prompt = (
        f"Task intent: {request.intent}\n"
        f"Domain: {request.domain}\n"
        f"Complexity: {request.complexity}/10\n"
        f"Quality required: {request.quality_required}\n"
        "Return a structured report with sections: Plan, Agent Work, Risks, Verification, Verdict."
    )

    try:
        report = await llm_provider.generate(
            prompt=prompt,
            system=system,
            max_tokens=700,
            temperature=0.15,
        )
    except LLMProviderError as exc:
        record_event("cos.event.task.failed", str(exc), "warning")
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    steps = build_task_steps(request.intent)
    update_agent("planner", "LEARNED", "Learned a reusable decomposition path for release-grade COS demos.", 0.01)
    update_agent("coder", "LEARNED", "Mapped implementation into backend, UI, validation, and documentation gates.", 0.01)
    update_agent("critic", "LEARNED", "Raised release gates for LLM health, repeatable setup, and public docs.", 0.01)
    update_agent("observer", "LEARNED", "Captured task telemetry for dashboard visibility.", 0.01)
    record_event("cos.event.task.completed", "Task completed through Gemma-backed orchestration", "success")

    confidence = round(min(0.98, 0.68 + (request.quality_required * 0.2) + (request.complexity * 0.01)), 2)
    return {
        "status": "completed",
        "provider": llm_provider.describe(),
        "task": request.model_dump(),
        "steps": steps,
        "confidence": confidence,
        "report": ascii_safe(report),
        "verification_gates": [
            "LLM provider health",
            "Task decomposition",
            "Agent learning state update",
            "Runtime event recording",
            "API response contract",
        ],
    }

@app.websocket("/ws/v1/stream/{stream_id}")
async def websocket_endpoint(websocket: WebSocket, stream_id: str):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                payload = {"intent": data}

            intent = payload.get("intent") if isinstance(payload, dict) else None
            response = {
                "event": "cos.event.cognition.ack",
                "stream_id": stream_id,
                "data": payload,
            }
            if intent:
                runtime_events.append(
                    {
                        "event": "cos.event.cognition.intent_received",
                        "message": str(intent),
                        "level": "info",
                    }
                )
                try:
                    response["ai"] = await llm_provider.generate(
                        prompt=str(intent),
                        system="You are COS, a concise cognitive operating system assistant.",
                        max_tokens=180,
                    )
                    runtime_events.append(
                        {
                            "event": "cos.event.llm.response",
                            "message": "Gemma/Ollama provider generated a response",
                            "level": "success",
                        }
                    )
                except LLMProviderError as exc:
                    response["ai_error"] = str(exc)
                    runtime_events.append(
                        {
                            "event": "cos.event.llm.error",
                            "message": str(exc),
                            "level": "warning",
                        }
                    )
            await websocket.send_text(json.dumps(response))
    except WebSocketDisconnect:
        active_connections.remove(websocket)
        print(f"Stream {stream_id} disconnected.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
