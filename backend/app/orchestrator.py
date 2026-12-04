from __future__ import annotations

import asyncio
import json
import threading
import time
import uuid
from collections.abc import Callable
from collections import defaultdict
from typing import Any

from .config import Settings
from .db import Database, utc_now_iso
from .llm.client import AgentLLMClient
from .schemas import (
    ActionDecisionRequest,
    AttemptRecord,
    PlanDecisionRequest,
    RunRecord,
    StepRecord,
)
from .tools import ToolRegistry
from .tools.base import ToolContext, ToolError


class RunEventBus:
    """Thread-safe pub/sub event bus for streaming run updates over SSE."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[str]]]] = defaultdict(list)

    def subscribe(self, run_id: str, loop: asyncio.AbstractEventLoop) -> asyncio.Queue[str]:
        queue: asyncio.Queue[str] = asyncio.Queue()
        with self._lock:
            self._subscribers[run_id].append((loop, queue))
        return queue

    def unsubscribe(self, run_id: str, queue: asyncio.Queue[str]) -> None:
        with self._lock:
            subs = self._subscribers.get(run_id, [])
            self._subscribers[run_id] = [(lp, q) for lp, q in subs if q is not queue]
            if not self._subscribers[run_id]:
                self._subscribers.pop(run_id, None)

    def publish(self, run_id: str, event_name: str, data: dict[str, Any]) -> None:
        payload = json.dumps({"event": event_name, "data": data})
        with self._lock:
            subs = list(self._subscribers.get(run_id, []))
        for loop, queue in subs:
            if not loop.is_closed():
                loop.call_soon_threadsafe(queue.put_nowait, payload)


class WorkflowOrchestrator:
    def __init__(
        self,
        settings: Settings,
        db: Database,
        registry: ToolRegistry,
        llm: AgentLLMClient,
    ) -> None:
        self.settings = settings
        self.db = db
        self.registry = registry
        self.llm = llm
        self.event_bus = RunEventBus()

    def create_run_and_plan(self, task: str, simulate_transient_failure: bool = False) -> RunRecord:
        run_id = f"run_{uuid.uuid4().hex[:10]}"
        now = utc_now_iso()

        run = RunRecord(
            id=run_id,
            task=task.strip(),
            status="planning",
            llm_mode=self.llm.mode,
            llm_model=self.llm.model_name,
            simulate_transient_failure=simulate_transient_failure,
            created_at=now,
            updated_at=now,
        )
        self.db.create_run(run)
        self._record_event(run_id, "run_created", "Workflow run initialized.", {"task": run.task})

        try:
            plan = self.llm.create_plan(run.task, on_request=self._llm_request_observer(run_id))
        except Exception as exc:
            err_msg = f"Failed to generate execution plan: {exc}"
            self.db.update_run(run_id, status="failed", error=err_msg, completed_at=utc_now_iso())
            self._record_event(run_id, "planning_failed", err_msg)
            failed_run = self.db.get_run(run_id)
            assert failed_run is not None
            return failed_run

        steps: list[StepRecord] = []
        for planned in plan.steps:
            tool = self.registry.get(planned.tool_name)
            requires_approval = bool(tool.requires_approval) if tool else planned.requires_approval
            steps.append(
                StepRecord(
                    id=f"step_{uuid.uuid4().hex[:8]}",
                    run_id=run_id,
                    step_number=planned.step_number,
                    title=planned.title,
                    description=planned.description,
                    tool_name=planned.tool_name,
                    expected_output=planned.expected_output,
                    is_critical=planned.is_critical,
                    requires_approval=requires_approval,
                    approval_status="pending" if requires_approval else "not_required",
                    status="pending",
                    input_args=planned.planned_args,
                )
            )

        self.db.insert_steps(steps)
        self.db.update_run(run_id, status="awaiting_plan_approval", plan=plan)
        self._record_event(
            run_id,
            "plan_generated",
            f"Generated {len(steps)}-step execution plan awaiting human approval.",
            {"step_count": len(steps)},
        )

        updated = self.db.get_run(run_id)
        assert updated is not None
        self._publish_snapshot(updated, "plan_generated")
        return updated

    def decide_plan(self, run_id: str, decision: PlanDecisionRequest, *, run_async: bool = True) -> RunRecord:
        run = self.db.get_run(run_id)
        if not run:
            raise KeyError(f"Run '{run_id}' not found.")
        if run.status != "awaiting_plan_approval":
            raise ValueError(f"Run '{run_id}' is in state '{run.status}', not awaiting plan approval.")

        if not decision.approved:
            reason = decision.reason or "Plan rejected by operator before execution."
            for step in run.steps:
                if step.status == "pending":
                    step.status = "skipped"
                    self.db.update_step(step)
            final_result = self.llm.synthesize_result(
                run.task,
                run.steps,
                run_error=reason,
                on_request=self._llm_request_observer(run_id),
            )
            self.db.update_run(
                run_id,
                status="cancelled",
                error=reason,
                final_result=final_result,
                completed_at=utc_now_iso(),
            )
            self._record_event(run_id, "plan_rejected", reason)
            cancelled = self.db.get_run(run_id)
            assert cancelled is not None
            self._publish_snapshot(cancelled, "plan_rejected")
            return cancelled

        self.db.update_run(run_id, status="running", clear_error=True)
        self._record_event(run_id, "plan_approved", "Execution plan approved. Starting workflow.")
        started = self.db.get_run(run_id)
        assert started is not None
        self._publish_snapshot(started, "plan_approved")

        if run_async:
            thread = threading.Thread(target=self.execute_workflow, args=(run_id,), daemon=True)
            thread.start()
        else:
            self.execute_workflow(run_id)

        latest = self.db.get_run(run_id)
        assert latest is not None
        return latest

    def decide_action(self, run_id: str, decision: ActionDecisionRequest, *, run_async: bool = True) -> RunRecord:
        run = self.db.get_run(run_id)
        if not run:
            raise KeyError(f"Run '{run_id}' not found.")
        if run.status != "awaiting_action_approval":
            raise ValueError(f"Run '{run_id}' is in state '{run.status}', not awaiting action approval.")

        target = next((s for s in run.steps if s.id == decision.step_id), None)
        if not target:
            raise KeyError(f"Step '{decision.step_id}' not found in run '{run_id}'.")
        if target.status != "awaiting_approval":
            raise ValueError(f"Step '{target.id}' is '{target.status}', not awaiting approval.")

        if decision.modified_args is not None:
            target.input_args = decision.modified_args

        if not decision.approved:
            reason = decision.reason or "Human operator declined the data-modifying action."
            target.approval_status = "rejected"
            target.status = "failed"
            target.error = reason
            target.completed_at = utc_now_iso()
            self.db.update_step(target)
            self._record_event(
                run_id,
                "action_rejected",
                f"Step {target.step_number} ({target.tool_name}) declined: {reason}",
                {"step_id": target.id},
            )

            if target.is_critical:
                for rem in run.steps:
                    if rem.step_number > target.step_number and rem.status == "pending":
                        rem.status = "skipped"
                        self.db.update_step(rem)
                latest_run = self.db.get_run(run_id)
                assert latest_run is not None
                final_result = self.llm.synthesize_result(
                    latest_run.task,
                    latest_run.steps,
                    run_error=reason,
                    on_request=self._llm_request_observer(run_id),
                )
                self.db.update_run(
                    run_id,
                    status="failed",
                    error=reason,
                    final_result=final_result,
                    completed_at=utc_now_iso(),
                )
                done = self.db.get_run(run_id)
                assert done is not None
                self._publish_snapshot(done, "run_failed")
                return done

            # Non-critical step rejected -> resume remaining steps
            self.db.update_run(run_id, status="running")
            if run_async:
                thread = threading.Thread(target=self.execute_workflow, args=(run_id,), daemon=True)
                thread.start()
            else:
                self.execute_workflow(run_id)
            resumed = self.db.get_run(run_id)
            assert resumed is not None
            return resumed

        # Approved
        target.approval_status = "approved"
        target.status = "pending"
        self.db.update_step(target)
        self.db.update_run(run_id, status="running")
        self._record_event(
            run_id,
            "action_approved",
            f"Approved execution of Step {target.step_number} ({target.tool_name}).",
            {"step_id": target.id, "input_args": target.input_args},
        )
        snapshot = self.db.get_run(run_id)
        assert snapshot is not None
        self._publish_snapshot(snapshot, "action_approved")

        if run_async:
            thread = threading.Thread(target=self.execute_workflow, args=(run_id,), daemon=True)
            thread.start()
        else:
            self.execute_workflow(run_id)

        latest = self.db.get_run(run_id)
        assert latest is not None
        return latest

    def execute_workflow(self, run_id: str) -> None:
        run = self.db.get_run(run_id)
        if not run or run.status != "running":
            return

        for idx, step in enumerate(run.steps):
            if step.status in {"completed", "failed", "skipped"}:
                continue

            # Resolve arguments right before execution unless already human-approved with final args
            if step.approval_status != "approved":
                prior_steps = run.steps[:idx]
                resolved_args = self.llm.resolve_step_args(
                    run.task,
                    step,
                    prior_steps,
                    on_request=self._llm_request_observer(run_id),
                )
                step.input_args = resolved_args
                self.db.update_step(step)

            # Human-in-the-loop gate for data-modifying tools
            if step.requires_approval and step.approval_status == "pending":
                step.status = "awaiting_approval"
                self.db.update_step(step)
                self.db.update_run(run_id, status="awaiting_action_approval")
                self._record_event(
                    run_id,
                    "action_approval_required",
                    f"Step {step.step_number} ({step.tool_name}) requires human approval before modifying data.",
                    {"step_id": step.id, "input_args": step.input_args},
                )
                paused = self.db.get_run(run_id)
                assert paused is not None
                self._publish_snapshot(paused, "action_approval_required")
                return

            success = self._execute_single_step(run, step)
            if not success and step.is_critical:
                # Halt remaining workflow cleanly on critical step failure
                for rem in run.steps[idx + 1 :]:
                    if rem.status == "pending":
                        rem.status = "skipped"
                        self.db.update_step(rem)

                halt_msg = f"Execution halted: critical Step {step.step_number} ({step.tool_name}) failed — {step.error}"
                self._record_event(run_id, "workflow_halted", halt_msg, {"step_id": step.id})
                refreshed = self.db.get_run(run_id)
                assert refreshed is not None
                final_result = self.llm.synthesize_result(
                    refreshed.task,
                    refreshed.steps,
                    run_error=halt_msg,
                    on_request=self._llm_request_observer(run_id),
                )
                self.db.update_run(
                    run_id,
                    status="failed",
                    error=halt_msg,
                    final_result=final_result,
                    completed_at=utc_now_iso(),
                )
                failed_run = self.db.get_run(run_id)
                assert failed_run is not None
                self._publish_snapshot(failed_run, "run_failed")
                return

        # All steps processed
        refreshed = self.db.get_run(run_id)
        assert refreshed is not None
        any_failed = any(s.status == "failed" for s in refreshed.steps)
        any_completed = any(s.status == "completed" for s in refreshed.steps)
        final_status = "completed" if any_completed or not any_failed else "failed"
        run_error = (
            "One or more non-critical steps failed." if any_failed and final_status == "completed" else None
        )

        final_result = self.llm.synthesize_result(
            refreshed.task,
            refreshed.steps,
            run_error=run_error,
            on_request=self._llm_request_observer(run_id),
        )
        self.db.update_run(
            run_id,
            status=final_status,
            error=run_error,
            final_result=final_result,
            completed_at=utc_now_iso(),
        )
        self._record_event(
            run_id,
            "run_completed" if final_status == "completed" else "run_failed",
            "Workflow execution finished and grounded final result generated.",
        )
        completed_run = self.db.get_run(run_id)
        assert completed_run is not None
        self._publish_snapshot(completed_run, "run_completed")

    def _execute_single_step(self, run: RunRecord, step: StepRecord) -> bool:
        tool = self.registry.get(step.tool_name)
        if tool is None:
            step.status = "failed"
            step.error = f"Unknown tool '{step.tool_name}'."
            step.completed_at = utc_now_iso()
            self.db.update_step(step)
            return False

        step.status = "running"
        step.started_at = utc_now_iso()
        step.error = None
        self.db.update_step(step)
        self._record_event(
            run.id,
            "step_started",
            f"Executing Step {step.step_number}: {step.title} ({step.tool_name}).",
            {"step_id": step.id, "input_args": step.input_args},
        )
        snap = self.db.get_run(run.id)
        if snap:
            self._publish_snapshot(snap, "step_started")

        max_attempts = 1 + max(0, self.settings.max_tool_retries)
        total_start = time.perf_counter()

        for attempt_num in range(1, max_attempts + 1):
            att_started_iso = utc_now_iso()
            att_start = time.perf_counter()
            ctx = ToolContext(
                run_id=run.id,
                attempt_number=attempt_num,
                simulate_transient_failure=run.simulate_transient_failure,
                db=self.db,
            )

            try:
                output = tool.validate_and_run(step.input_args, ctx)
                att_ms = max(1, int((time.perf_counter() - att_start) * 1000))
                total_ms = max(1, int((time.perf_counter() - total_start) * 1000))

                step.attempts.append(
                    AttemptRecord(
                        attempt_number=attempt_num,
                        status="success",
                        input_args=dict(step.input_args),
                        started_at=att_started_iso,
                        finished_at=utc_now_iso(),
                        duration_ms=att_ms,
                    )
                )
                step.status = "completed"
                step.output_data = output
                step.error = None
                step.completed_at = utc_now_iso()
                step.duration_ms = total_ms
                self.db.update_step(step)
                self._record_event(
                    run.id,
                    "step_completed",
                    f"Step {step.step_number} ({step.tool_name}) completed in {total_ms}ms.",
                    {"step_id": step.id, "attempt": attempt_num},
                )
                snap = self.db.get_run(run.id)
                if snap:
                    self._publish_snapshot(snap, "step_completed")
                return True

            except ToolError as exc:
                att_ms = max(1, int((time.perf_counter() - att_start) * 1000))
                step.attempts.append(
                    AttemptRecord(
                        attempt_number=attempt_num,
                        status="error",
                        error_type=exc.error_type,
                        error=exc.message,
                        input_args=dict(step.input_args),
                        started_at=att_started_iso,
                        finished_at=utc_now_iso(),
                        duration_ms=att_ms,
                    )
                )

                if exc.retryable and attempt_num < max_attempts:
                    step.retry_count += 1
                    step.error = f"Attempt {attempt_num} failed ({exc.error_type}): {exc.message} — Retrying..."
                    self.db.update_step(step)
                    self._record_event(
                        run.id,
                        "step_retrying",
                        f"Step {step.step_number} ({step.tool_name}) transient failure; retrying (attempt {attempt_num + 1}/{max_attempts}).",
                        {"step_id": step.id, "error": exc.message},
                    )
                    snap = self.db.get_run(run.id)
                    if snap:
                        self._publish_snapshot(snap, "step_retrying")
                    time.sleep(self.settings.retry_backoff_seconds * attempt_num)
                    continue

                # Non-retryable error or retries exhausted
                total_ms = max(1, int((time.perf_counter() - total_start) * 1000))
                step.status = "failed"
                step.error = exc.message
                step.completed_at = utc_now_iso()
                step.duration_ms = total_ms
                self.db.update_step(step)
                self._record_event(
                    run.id,
                    "step_failed",
                    f"Step {step.step_number} ({step.tool_name}) failed: {exc.message}",
                    {"step_id": step.id, "error_type": exc.error_type},
                )
                snap = self.db.get_run(run.id)
                if snap:
                    self._publish_snapshot(snap, "step_failed")
                return False

            except Exception as exc:
                att_ms = max(1, int((time.perf_counter() - att_start) * 1000))
                total_ms = max(1, int((time.perf_counter() - total_start) * 1000))
                err_msg = f"Unexpected tool execution error: {exc}"
                step.attempts.append(
                    AttemptRecord(
                        attempt_number=attempt_num,
                        status="error",
                        error_type="UnexpectedError",
                        error=err_msg,
                        input_args=dict(step.input_args),
                        started_at=att_started_iso,
                        finished_at=utc_now_iso(),
                        duration_ms=att_ms,
                    )
                )
                step.status = "failed"
                step.error = err_msg
                step.completed_at = utc_now_iso()
                step.duration_ms = total_ms
                self.db.update_step(step)
                self._record_event(
                    run.id,
                    "step_failed",
                    f"Step {step.step_number} ({step.tool_name}) failed unexpectedly: {exc}",
                    {"step_id": step.id},
                )
                snap = self.db.get_run(run.id)
                if snap:
                    self._publish_snapshot(snap, "step_failed")
                return False

        return False

    def _record_event(
        self,
        run_id: str,
        event_type: str,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.db.add_event(run_id, event_type, message, payload)

    def _llm_request_observer(self, run_id: str) -> Callable[[dict[str, Any]], None]:
        def record(telemetry: dict[str, Any]) -> None:
            fallback = " with secondary fallback" if telemetry["fallback_used"] else ""
            self._record_event(
                run_id,
                "llm_request",
                (
                    f"{telemetry['operation']} via {telemetry['provider']} "
                    f"({telemetry['model']}) finished {telemetry['status']} "
                    f"in {telemetry['latency_ms']}ms{fallback}."
                ),
                telemetry,
            )

        return record

    def _publish_snapshot(self, run: RunRecord, event_name: str) -> None:
        self.event_bus.publish(run.id, event_name, run.model_dump())
