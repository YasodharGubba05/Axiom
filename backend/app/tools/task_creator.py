from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

from ..db import utc_now_iso
from ..schemas import CreatedTaskRecord
from .base import BaseTool, ToolContext


class TaskCreatorInput(BaseModel):
    title: str = Field(
        ...,
        min_length=3,
        max_length=160,
        description="Concise actionable task title.",
    )
    description: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Detailed follow-up instructions grounded in customer/document findings.",
    )
    priority: Literal["low", "medium", "high", "urgent"] = Field(
        default="high",
        description="Task urgency level.",
    )
    assignee: str = Field(
        default="Sarah Chen (CSM)",
        min_length=2,
        max_length=100,
        description="Owner or team assigned to execute the follow-up task.",
    )
    customer_id: str | None = Field(
        default=None,
        description="Associated CRM customer ID if applicable (e.g. CUST-101).",
    )
    customer_name: str | None = Field(
        default=None,
        description="Associated customer name if applicable.",
    )
    due_date: str | None = Field(
        default=None,
        description="Target due date in YYYY-MM-DD format.",
    )


class TaskCreatorTool(BaseTool):
    name = "task_creator"
    display_name = "Task Creator"
    description = (
        "Create a tracked follow-up task in the workspace task queue and return its generated task ID. "
        "Modifies persistent state and requires human approval before execution."
    )
    requires_approval = True
    mutates_data = True
    input_model = TaskCreatorInput

    def execute(self, args: TaskCreatorInput, ctx: ToolContext) -> dict[str, Any]:
        time.sleep(0.25)

        seq = ctx.db.next_task_sequence()
        task_id = f"TASK-{seq}"
        due_date = args.due_date or (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d")
        created_at = utc_now_iso()

        record = CreatedTaskRecord(
            task_id=task_id,
            title=args.title.strip(),
            description=args.description.strip(),
            customer_id=args.customer_id,
            customer_name=args.customer_name,
            priority=args.priority,
            assignee=args.assignee.strip(),
            due_date=due_date,
            status="open",
            created_at=created_at,
            run_id=ctx.run_id,
        )
        ctx.db.insert_created_task(record)

        return {
            "task_id": record.task_id,
            "status": record.status,
            "title": record.title,
            "priority": record.priority,
            "assignee": record.assignee,
            "customer_id": record.customer_id,
            "customer_name": record.customer_name,
            "due_date": record.due_date,
            "created_at": record.created_at,
        }
