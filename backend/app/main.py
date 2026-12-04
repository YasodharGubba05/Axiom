from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import get_settings
from .db import Database
from .llm.client import AgentLLMClient
from .orchestrator import WorkflowOrchestrator
from .schemas import (
    ActionDecisionRequest,
    CreatedTaskRecord,
    CreateRunRequest,
    ExecutionTraceResponse,
    HealthResponse,
    PlanDecisionRequest,
    RunRecord,
    RunSummaryItem,
    ToolStatusInfo,
)
from .tools import ToolRegistry

settings = get_settings()
db = Database(settings.database_path)
registry = ToolRegistry()
llm_client = AgentLLMClient(settings, registry)
orchestrator = WorkflowOrchestrator(settings, db, registry, llm_client)

app = FastAPI(
    title="AgentOps Lite API",
    version="1.0.0",
    description="Lightweight AI workflow planning, tool execution, and monitoring API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        llm_mode=llm_client.mode,
        llm_model=llm_client.model_name,
        database_connected=db.health_check(),
        tools_loaded=len(registry.all()),
    )


@app.get("/api/tools", response_model=list[ToolStatusInfo])
def list_tools() -> list[ToolStatusInfo]:
    metrics = db.get_tool_metrics()
    result: list[ToolStatusInfo] = []
    for tool in registry.all():
        m = metrics.get(tool.name, {"total_calls": 0, "failed_calls": 0, "total_duration_ms": 0})
        total = m["total_calls"]
        failed = m["failed_calls"]
        avg_ms = round(m["total_duration_ms"] / total, 1) if total > 0 else 0.0
        status = "degraded" if total >= 3 and (failed / total) > 0.5 else "healthy"
        result.append(
            ToolStatusInfo(
                name=tool.name,
                display_name=tool.display_name,
                description=tool.description,
                requires_approval=tool.requires_approval,
                mutates_data=tool.mutates_data,
                status=status,
                total_calls=total,
                failed_calls=failed,
                avg_latency_ms=avg_ms,
                input_schema=tool.json_schema(),
            )
        )
    return result


@app.get("/api/tasks", response_model=list[CreatedTaskRecord])
def list_created_tasks() -> list[CreatedTaskRecord]:
    return db.list_created_tasks()


@app.get("/api/runs", response_model=list[RunSummaryItem])
def list_runs(limit: int = 50) -> list[RunSummaryItem]:
    return db.list_runs(limit=min(max(limit, 1), 100))


@app.post("/api/runs", response_model=RunRecord, status_code=201)
def create_run(payload: CreateRunRequest) -> RunRecord:
    return orchestrator.create_run_and_plan(
        task=payload.task,
        simulate_transient_failure=payload.simulate_transient_failure,
    )


@app.get("/api/runs/{run_id}", response_model=RunRecord)
def get_run(run_id: str) -> RunRecord:
    run = db.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    return run


@app.post("/api/runs/{run_id}/plan-decision", response_model=RunRecord)
def decide_plan(run_id: str, decision: PlanDecisionRequest) -> RunRecord:
    try:
        return orchestrator.decide_plan(run_id, decision, run_async=True)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/runs/{run_id}/action-decision", response_model=RunRecord)
def decide_action(run_id: str, decision: ActionDecisionRequest) -> RunRecord:
    try:
        return orchestrator.decide_action(run_id, decision, run_async=True)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/runs/{run_id}/trace", response_model=ExecutionTraceResponse)
def get_execution_trace(run_id: str) -> ExecutionTraceResponse:
    run = db.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    events = db.list_events(run_id)
    tasks = db.list_created_tasks(run_id=run_id)
    return ExecutionTraceResponse(run=run, events=events, created_tasks=tasks)


@app.get("/api/runs/{run_id}/stream")
async def stream_run(run_id: str, request: Request) -> StreamingResponse:
    run = db.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    loop = asyncio.get_running_loop()
    queue = orchestrator.event_bus.subscribe(run_id, loop)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            initial = json.dumps({"event": "snapshot", "data": run.model_dump()})
            yield f"data: {initial}\n\n"

            terminal_states = {"completed", "failed", "cancelled"}
            if run.status in terminal_states:
                return

            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {msg}\n\n"
                    parsed = json.loads(msg)
                    if parsed.get("data", {}).get("status") in terminal_states:
                        break
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            orchestrator.event_bus.unsubscribe(run_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
