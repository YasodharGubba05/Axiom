from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

ToolName = Literal["crm_lookup", "doc_search", "task_creator"]
StepStatus = Literal["pending", "running", "awaiting_approval", "completed", "failed", "skipped"]
RunStatus = Literal[
    "planning",
    "awaiting_plan_approval",
    "running",
    "awaiting_action_approval",
    "completed",
    "failed",
    "cancelled",
]
ApprovalStatus = Literal["not_required", "pending", "approved", "rejected"]
LLMMode = Literal["openai", "local"]


class AttemptRecord(BaseModel):
    attempt_number: int
    status: Literal["success", "error"]
    error_type: str | None = None
    error: str | None = None
    input_args: dict[str, Any] = Field(default_factory=dict)
    started_at: str
    finished_at: str
    duration_ms: int


class PlannedStep(BaseModel):
    step_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=2)
    description: str = Field(..., min_length=4)
    tool_name: ToolName
    expected_output: str = Field(..., min_length=2)
    is_critical: bool = True
    requires_approval: bool = False
    planned_args: dict[str, Any] = Field(default_factory=dict)


class ExecutionPlan(BaseModel):
    goal_summary: str
    reasoning: str
    steps: list[PlannedStep] = Field(..., min_length=1, max_length=8)


class StepRecord(BaseModel):
    id: str
    run_id: str
    step_number: int
    title: str
    description: str
    tool_name: ToolName
    expected_output: str
    is_critical: bool
    requires_approval: bool
    approval_status: ApprovalStatus = "not_required"
    status: StepStatus = "pending"
    input_args: dict[str, Any] = Field(default_factory=dict)
    output_data: dict[str, Any] | None = None
    error: str | None = None
    retry_count: int = 0
    attempts: list[AttemptRecord] = Field(default_factory=list)
    started_at: str | None = None
    completed_at: str | None = None
    duration_ms: int | None = None


class FinalResult(BaseModel):
    summary: str
    completed_actions: list[str] = Field(default_factory=list)
    failed_actions: list[str] = Field(default_factory=list)
    skipped_actions: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    grounded_in_tools: bool = True


class RunRecord(BaseModel):
    id: str
    task: str
    status: RunStatus
    llm_mode: LLMMode
    llm_model: str
    simulate_transient_failure: bool = False
    plan: ExecutionPlan | None = None
    steps: list[StepRecord] = Field(default_factory=list)
    final_result: FinalResult | None = None
    error: str | None = None
    created_at: str
    updated_at: str
    completed_at: str | None = None


class RunSummaryItem(BaseModel):
    id: str
    task: str
    status: RunStatus
    llm_mode: LLMMode
    step_count: int
    completed_steps: int
    failed_steps: int
    created_at: str
    completed_at: str | None = None


class CreateRunRequest(BaseModel):
    task: str = Field(..., min_length=4, max_length=1500)
    simulate_transient_failure: bool = False


class PlanDecisionRequest(BaseModel):
    approved: bool
    reason: str | None = None


class ActionDecisionRequest(BaseModel):
    step_id: str
    approved: bool
    modified_args: dict[str, Any] | None = None
    reason: str | None = None


class ToolStatusInfo(BaseModel):
    name: ToolName
    display_name: str
    description: str
    requires_approval: bool
    mutates_data: bool
    status: Literal["healthy", "degraded"] = "healthy"
    total_calls: int = 0
    failed_calls: int = 0
    avg_latency_ms: float = 0.0
    input_schema: dict[str, Any]


class CreatedTaskRecord(BaseModel):
    task_id: str
    title: str
    description: str
    customer_id: str | None = None
    customer_name: str | None = None
    priority: str
    assignee: str
    due_date: str | None = None
    status: str
    created_at: str
    run_id: str | None = None


class ExecutionEvent(BaseModel):
    id: int | None = None
    run_id: str
    event_type: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: str


class ExecutionTraceResponse(BaseModel):
    run: RunRecord
    events: list[ExecutionEvent]
    created_tasks: list[CreatedTaskRecord] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    llm_mode: LLMMode
    llm_model: str
    database_connected: bool
    tools_loaded: int
