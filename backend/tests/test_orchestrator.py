from __future__ import annotations

import pytest

from app.config import Settings
from app.db import Database
from app.llm.client import AgentLLMClient
from app.orchestrator import WorkflowOrchestrator
from app.schemas import ActionDecisionRequest, PlanDecisionRequest
from app.tools import ToolRegistry


def make_orchestrator(tmp_path) -> WorkflowOrchestrator:
    settings = Settings(
        openai_api_key="",
        openai_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
        force_local=True,
        database_path=str(tmp_path / "orchestrator_test.db"),
        max_tool_retries=2,
        retry_backoff_seconds=0.01,
    )
    db = Database(settings.database_path)
    registry = ToolRegistry()
    llm = AgentLLMClient(settings, registry)
    return WorkflowOrchestrator(settings, db, registry, llm)


def test_acme_workflow_with_plan_and_action_approval(tmp_path):
    orch = make_orchestrator(tmp_path)
    run = orch.create_run_and_plan(
        "Find the customer Acme Corp, check their recent support issues, check SLA escalation policy, and create a follow-up task."
    )
    assert run.status == "awaiting_plan_approval"
    assert run.plan is not None
    assert [s.tool_name for s in run.steps] == ["crm_lookup", "doc_search", "task_creator"]
    assert run.steps[2].requires_approval is True

    paused = orch.decide_plan(run.id, PlanDecisionRequest(approved=True), run_async=False)
    assert paused.status == "awaiting_action_approval"
    assert paused.steps[0].status == "completed"
    assert paused.steps[1].status == "completed"
    assert paused.steps[2].status == "awaiting_approval"

    completed = orch.decide_action(
        run.id,
        ActionDecisionRequest(step_id=paused.steps[2].id, approved=True),
        run_async=False,
    )
    assert completed.status == "completed"
    assert completed.steps[2].status == "completed"
    assert completed.steps[2].output_data is not None
    assert completed.steps[2].output_data["task_id"].startswith("TASK-")
    assert completed.final_result is not None
    assert len(completed.final_result.completed_actions) == 3
    assert len(completed.final_result.failed_actions) == 0


def test_transient_failure_retries_and_succeeds(tmp_path):
    orch = make_orchestrator(tmp_path)
    run = orch.create_run_and_plan(
        "Find the customer Acme Corp and check their recent support issues.",
        simulate_transient_failure=True,
    )
    done = orch.decide_plan(run.id, PlanDecisionRequest(approved=True), run_async=False)
    assert done.status == "completed"
    crm_step = done.steps[0]
    assert crm_step.status == "completed"
    assert crm_step.retry_count == 1
    assert len(crm_step.attempts) == 2
    assert crm_step.attempts[0].status == "error"
    assert crm_step.attempts[1].status == "success"


def test_critical_step_failure_halts_remaining_steps(tmp_path):
    orch = make_orchestrator(tmp_path)
    run = orch.create_run_and_plan(
        "Find customer Unknown Widgets Inc, check SLA policy, and create a follow-up task."
    )
    failed = orch.decide_plan(run.id, PlanDecisionRequest(approved=True), run_async=False)
    assert failed.status == "failed"
    assert failed.steps[0].status == "failed"
    assert failed.steps[1].status == "skipped"
    assert failed.steps[2].status == "skipped"
    assert failed.final_result is not None
    assert len(failed.final_result.failed_actions) == 1
    assert len(failed.final_result.skipped_actions) == 2
    assert "TASK-" not in failed.final_result.summary


def test_rejected_mutating_action_never_reports_success(tmp_path):
    orch = make_orchestrator(tmp_path)
    run = orch.create_run_and_plan(
        "Find customer Acme Corp, check their recent support issues, and create a follow-up task."
    )
    paused = orch.decide_plan(run.id, PlanDecisionRequest(approved=True), run_async=False)
    assert paused.status == "awaiting_action_approval"

    task_step = next(s for s in paused.steps if s.tool_name == "task_creator")
    after_reject = orch.decide_action(
        run.id,
        ActionDecisionRequest(step_id=task_step.id, approved=False, reason="Need manager sign-off first."),
        run_async=False,
    )
    assert after_reject.status == "failed"
    rejected_step = next(s for s in after_reject.steps if s.id == task_step.id)
    assert rejected_step.status == "failed"
    assert rejected_step.approval_status == "rejected"
    assert orch.db.list_created_tasks(run_id=run.id) == []
    assert after_reject.final_result is not None
    assert len(after_reject.final_result.failed_actions) == 1
