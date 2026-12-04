from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .schemas import (
    AttemptRecord,
    CreatedTaskRecord,
    ExecutionEvent,
    ExecutionPlan,
    FinalResult,
    RunRecord,
    RunSummaryItem,
    StepRecord,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    task TEXT NOT NULL,
                    status TEXT NOT NULL,
                    llm_mode TEXT NOT NULL,
                    llm_model TEXT NOT NULL,
                    simulate_transient_failure INTEGER NOT NULL DEFAULT 0,
                    plan_json TEXT,
                    final_result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS run_steps (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    step_number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    expected_output TEXT NOT NULL,
                    is_critical INTEGER NOT NULL DEFAULT 1,
                    requires_approval INTEGER NOT NULL DEFAULT 0,
                    approval_status TEXT NOT NULL DEFAULT 'not_required',
                    status TEXT NOT NULL DEFAULT 'pending',
                    input_args_json TEXT NOT NULL DEFAULT '{}',
                    output_data_json TEXT,
                    error TEXT,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    attempts_json TEXT NOT NULL DEFAULT '[]',
                    started_at TEXT,
                    completed_at TEXT,
                    duration_ms INTEGER,
                    FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_run_steps_run_id ON run_steps(run_id, step_number);

                CREATE TABLE IF NOT EXISTS execution_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_events_run_id ON execution_events(run_id, id);

                CREATE TABLE IF NOT EXISTS created_tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    customer_id TEXT,
                    customer_name TEXT,
                    priority TEXT NOT NULL,
                    assignee TEXT NOT NULL,
                    due_date TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    run_id TEXT
                );
                """
            )

    def health_check(self) -> bool:
        try:
            with self.connect() as conn:
                conn.execute("SELECT 1;").fetchone()
            return True
        except Exception:
            return False

    def create_run(self, run: RunRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (
                    id, task, status, llm_mode, llm_model, simulate_transient_failure,
                    plan_json, final_result_json, error, created_at, updated_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run.id,
                    run.task,
                    run.status,
                    run.llm_mode,
                    run.llm_model,
                    1 if run.simulate_transient_failure else 0,
                    run.plan.model_dump_json() if run.plan else None,
                    run.final_result.model_dump_json() if run.final_result else None,
                    run.error,
                    run.created_at,
                    run.updated_at,
                    run.completed_at,
                ),
            )

    def update_run(
        self,
        run_id: str,
        *,
        status: str | None = None,
        plan: ExecutionPlan | None = None,
        final_result: FinalResult | None = None,
        error: str | None = None,
        clear_error: bool = False,
        completed_at: str | None = None,
    ) -> None:
        now = utc_now_iso()
        fields: list[str] = ["updated_at = ?"]
        values: list[Any] = [now]

        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if plan is not None:
            fields.append("plan_json = ?")
            values.append(plan.model_dump_json())
        if final_result is not None:
            fields.append("final_result_json = ?")
            values.append(final_result.model_dump_json())
        if error is not None:
            fields.append("error = ?")
            values.append(error)
        elif clear_error:
            fields.append("error = NULL")
        if completed_at is not None:
            fields.append("completed_at = ?")
            values.append(completed_at)

        values.append(run_id)
        with self.connect() as conn:
            conn.execute(f"UPDATE runs SET {', '.join(fields)} WHERE id = ?", values)

    def insert_steps(self, steps: list[StepRecord]) -> None:
        with self.connect() as conn:
            for step in steps:
                conn.execute(
                    """
                    INSERT INTO run_steps (
                        id, run_id, step_number, title, description, tool_name, expected_output,
                        is_critical, requires_approval, approval_status, status, input_args_json,
                        output_data_json, error, retry_count, attempts_json, started_at, completed_at, duration_ms
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        step.id,
                        step.run_id,
                        step.step_number,
                        step.title,
                        step.description,
                        step.tool_name,
                        step.expected_output,
                        1 if step.is_critical else 0,
                        1 if step.requires_approval else 0,
                        step.approval_status,
                        step.status,
                        json.dumps(step.input_args),
                        json.dumps(step.output_data) if step.output_data is not None else None,
                        step.error,
                        step.retry_count,
                        json.dumps([a.model_dump() for a in step.attempts]),
                        step.started_at,
                        step.completed_at,
                        step.duration_ms,
                    ),
                )

    def update_step(self, step: StepRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE run_steps SET
                    approval_status = ?,
                    status = ?,
                    input_args_json = ?,
                    output_data_json = ?,
                    error = ?,
                    retry_count = ?,
                    attempts_json = ?,
                    started_at = ?,
                    completed_at = ?,
                    duration_ms = ?
                WHERE id = ?
                """,
                (
                    step.approval_status,
                    step.status,
                    json.dumps(step.input_args),
                    json.dumps(step.output_data) if step.output_data is not None else None,
                    step.error,
                    step.retry_count,
                    json.dumps([a.model_dump() for a in step.attempts]),
                    step.started_at,
                    step.completed_at,
                    step.duration_ms,
                    step.id,
                ),
            )

    def get_run(self, run_id: str) -> RunRecord | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if not row:
                return None
            step_rows = conn.execute(
                "SELECT * FROM run_steps WHERE run_id = ? ORDER BY step_number ASC",
                (run_id,),
            ).fetchall()

        steps = [self._row_to_step(r) for r in step_rows]
        plan = ExecutionPlan.model_validate_json(row["plan_json"]) if row["plan_json"] else None
        final_result = (
            FinalResult.model_validate_json(row["final_result_json"]) if row["final_result_json"] else None
        )
        return RunRecord(
            id=row["id"],
            task=row["task"],
            status=row["status"],
            llm_mode=row["llm_mode"],
            llm_model=row["llm_model"],
            simulate_transient_failure=bool(row["simulate_transient_failure"]),
            plan=plan,
            steps=steps,
            final_result=final_result,
            error=row["error"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            completed_at=row["completed_at"],
        )

    def list_runs(self, limit: int = 50) -> list[RunSummaryItem]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT r.id, r.task, r.status, r.llm_mode, r.created_at, r.completed_at,
                       COUNT(s.id) AS step_count,
                       SUM(CASE WHEN s.status = 'completed' THEN 1 ELSE 0 END) AS completed_steps,
                       SUM(CASE WHEN s.status = 'failed' THEN 1 ELSE 0 END) AS failed_steps
                FROM runs r
                LEFT JOIN run_steps s ON s.run_id = r.id
                GROUP BY r.id
                ORDER BY r.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            RunSummaryItem(
                id=row["id"],
                task=row["task"],
                status=row["status"],
                llm_mode=row["llm_mode"],
                step_count=row["step_count"] or 0,
                completed_steps=row["completed_steps"] or 0,
                failed_steps=row["failed_steps"] or 0,
                created_at=row["created_at"],
                completed_at=row["completed_at"],
            )
            for row in rows
        ]

    def add_event(self, run_id: str, event_type: str, message: str, payload: dict[str, Any] | None = None) -> ExecutionEvent:
        now = utc_now_iso()
        payload_obj = payload or {}
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO execution_events (run_id, event_type, message, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (run_id, event_type, message, json.dumps(payload_obj), now),
            )
            event_id = cur.lastrowid

        return ExecutionEvent(
            id=event_id,
            run_id=run_id,
            event_type=event_type,
            message=message,
            payload=payload_obj,
            created_at=now,
        )

    def list_events(self, run_id: str) -> list[ExecutionEvent]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM execution_events WHERE run_id = ? ORDER BY id ASC",
                (run_id,),
            ).fetchall()
        return [
            ExecutionEvent(
                id=row["id"],
                run_id=row["run_id"],
                event_type=row["event_type"],
                message=row["message"],
                payload=json.loads(row["payload_json"]) if row["payload_json"] else {},
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def insert_created_task(self, task: CreatedTaskRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO created_tasks (
                    task_id, title, description, customer_id, customer_name,
                    priority, assignee, due_date, status, created_at, run_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task.task_id,
                    task.title,
                    task.description,
                    task.customer_id,
                    task.customer_name,
                    task.priority,
                    task.assignee,
                    task.due_date,
                    task.status,
                    task.created_at,
                    task.run_id,
                ),
            )

    def list_created_tasks(self, run_id: str | None = None) -> list[CreatedTaskRecord]:
        with self.connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM created_tasks WHERE run_id = ? ORDER BY created_at DESC",
                    (run_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM created_tasks ORDER BY created_at DESC LIMIT 50"
                ).fetchall()
        return [
            CreatedTaskRecord(
                task_id=row["task_id"],
                title=row["title"],
                description=row["description"],
                customer_id=row["customer_id"],
                customer_name=row["customer_name"],
                priority=row["priority"],
                assignee=row["assignee"],
                due_date=row["due_date"],
                status=row["status"],
                created_at=row["created_at"],
                run_id=row["run_id"],
            )
            for row in rows
        ]

    def next_task_sequence(self) -> int:
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM created_tasks").fetchone()
        return 1042 + (row["cnt"] if row else 0)

    def get_tool_metrics(self) -> dict[str, dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT tool_name, attempts_json FROM run_steps").fetchall()

        metrics: dict[str, dict[str, Any]] = {}
        for row in rows:
            tool_name = row["tool_name"]
            bucket = metrics.setdefault(
                tool_name, {"total_calls": 0, "failed_calls": 0, "total_duration_ms": 0}
            )
            attempts = json.loads(row["attempts_json"]) if row["attempts_json"] else []
            for att in attempts:
                bucket["total_calls"] += 1
                if att.get("status") == "error":
                    bucket["failed_calls"] += 1
                bucket["total_duration_ms"] += int(att.get("duration_ms") or 0)
        return metrics

    @staticmethod
    def _row_to_step(row: sqlite3.Row) -> StepRecord:
        attempts_raw = json.loads(row["attempts_json"]) if row["attempts_json"] else []
        return StepRecord(
            id=row["id"],
            run_id=row["run_id"],
            step_number=row["step_number"],
            title=row["title"],
            description=row["description"],
            tool_name=row["tool_name"],
            expected_output=row["expected_output"],
            is_critical=bool(row["is_critical"]),
            requires_approval=bool(row["requires_approval"]),
            approval_status=row["approval_status"],
            status=row["status"],
            input_args=json.loads(row["input_args_json"]) if row["input_args_json"] else {},
            output_data=json.loads(row["output_data_json"]) if row["output_data_json"] else None,
            error=row["error"],
            retry_count=row["retry_count"] or 0,
            attempts=[AttemptRecord.model_validate(a) for a in attempts_raw],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            duration_ms=row["duration_ms"],
        )
