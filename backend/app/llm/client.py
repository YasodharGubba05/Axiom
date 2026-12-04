from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from typing import Any, TypeVar

from openai import APIConnectionError, APIStatusError, APITimeoutError, InternalServerError, OpenAI, RateLimitError

from ..config import Settings
from ..data.mock_data import MOCK_CUSTOMERS
from ..schemas import (
    ExecutionPlan,
    FinalResult,
    LLMMode,
    PlannedStep,
    StepRecord,
)
from ..tools import ToolRegistry
from .prompts import (
    PLANNING_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
    TOOL_CALL_SYSTEM_PROMPT,
)

T = TypeVar("T")


class AgentLLMClient:
    """Provides structured planning, tool-call argument resolution, and grounded final synthesis.

    Uses the OpenAI API (structured outputs + function calling) when OPENAI_API_KEY is configured,
    and falls back cleanly to a deterministic local engine when no API key is present.
    """

    def __init__(self, settings: Settings, registry: ToolRegistry) -> None:
        self.settings = settings
        self.registry = registry
        self._client: OpenAI | None = None
        self._secondary_client: OpenAI | None = None
        if settings.use_live_llm:
            self._client = OpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                timeout=settings.llm_timeout_seconds,
                max_retries=0,
            )
            if settings.secondary_llm_api_key and settings.secondary_llm_base_url:
                self._secondary_client = OpenAI(
                    api_key=settings.secondary_llm_api_key,
                    base_url=settings.secondary_llm_base_url,
                    timeout=settings.llm_timeout_seconds,
                    max_retries=0,
                )

    @property
    def local_model_name(self) -> str:
        return "agentops-local-deterministic-v1"

    @property
    def mode(self) -> LLMMode:
        return "openai" if self._client is not None else "local"

    @property
    def model_name(self) -> str:
        return self.settings.llm_model if self._client is not None else self.local_model_name

    def create_plan(
        self,
        task: str,
        on_request: Callable[[dict[str, Any]], None] | None = None,
    ) -> ExecutionPlan:
        return self._run_request(
            "planning",
            lambda: self._plan_with_openai(task),
            (
                lambda: self._plan_with_openai(
                    task,
                    self._secondary_client,
                    self.settings.secondary_llm_model or self.settings.llm_model,
                )
                if self._secondary_client is not None
                else None
            ),
            lambda: self._plan_locally(task),
            on_request,
        )

    def resolve_step_args(
        self,
        task: str,
        step: StepRecord,
        prior_steps: list[StepRecord],
        on_request: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        return self._run_request(
            "tool_argument_resolution",
            lambda: self._resolve_args_with_openai(task, step, prior_steps),
            (
                lambda: self._resolve_args_with_openai(
                    task,
                    step,
                    prior_steps,
                    self._secondary_client,
                    self.settings.secondary_llm_model or self.settings.llm_model,
                )
                if self._secondary_client is not None
                else None
            ),
            lambda: self._resolve_args_locally(task, step, prior_steps),
            on_request,
        )

    def synthesize_result(
        self,
        task: str,
        steps: list[StepRecord],
        run_error: str | None = None,
        on_request: Callable[[dict[str, Any]], None] | None = None,
    ) -> FinalResult:
        return self._run_request(
            "result_synthesis",
            lambda: self._synthesize_with_openai(task, steps, run_error),
            (
                lambda: self._synthesize_with_openai(
                    task,
                    steps,
                    run_error,
                    self._secondary_client,
                    self.settings.secondary_llm_model or self.settings.llm_model,
                )
                if self._secondary_client is not None
                else None
            ),
            lambda: self._synthesize_locally(task, steps, run_error),
            on_request,
        )

    def _run_request(
        self,
        operation: str,
        primary_call: Callable[[], T],
        secondary_call: Callable[[], T | None],
        local_call: Callable[[], T],
        on_request: Callable[[dict[str, Any]], None] | None,
    ) -> T:
        started = time.perf_counter()
        attempts: list[dict[str, Any]] = []
        fallback_used = False

        def finish(result: T | None, provider: str, model: str, status: str, error: Exception | None = None) -> T:
            telemetry: dict[str, Any] = {
                "operation": operation,
                "provider": provider,
                "model": model,
                "status": status,
                "latency_ms": max(1, int((time.perf_counter() - started) * 1000)),
                "fallback_used": fallback_used,
                "attempts": attempts,
            }
            if error is not None:
                telemetry["error_type"] = type(error).__name__
            if on_request is not None:
                on_request(telemetry)
            if error is not None:
                raise error
            assert result is not None
            return result

        if self._client is None:
            local_started = time.perf_counter()
            try:
                result = local_call()
            except Exception as exc:
                return finish(None, "Local deterministic", self.local_model_name, "failed", exc)
            attempts.append(
                {
                    "provider": "Local deterministic",
                    "model": self.local_model_name,
                    "status": "success",
                    "latency_ms": max(1, int((time.perf_counter() - local_started) * 1000)),
                }
            )
            return finish(result, "Local deterministic", self.local_model_name, "success")

        primary_started = time.perf_counter()
        try:
            result = primary_call()
        except Exception as primary_error:
            attempts.append(
                {
                    "provider": self.settings.openai_provider,
                    "model": self.settings.llm_model,
                    "status": "error",
                    "error_type": type(primary_error).__name__,
                    "latency_ms": max(1, int((time.perf_counter() - primary_started) * 1000)),
                }
            )
            if self._secondary_client is not None and self._is_transient_error(primary_error):
                secondary_started = time.perf_counter()
                try:
                    result = secondary_call()
                except Exception as secondary_error:
                    attempts.append(
                        {
                            "provider": self.settings.secondary_llm_provider,
                            "model": self.settings.secondary_llm_model or self.settings.llm_model,
                            "status": "error",
                            "error_type": type(secondary_error).__name__,
                            "latency_ms": max(1, int((time.perf_counter() - secondary_started) * 1000)),
                        }
                    )
                else:
                    if result is not None:
                        fallback_used = True
                        attempts.append(
                            {
                                "provider": self.settings.secondary_llm_provider,
                                "model": self.settings.secondary_llm_model or self.settings.llm_model,
                                "status": "success",
                                "latency_ms": max(1, int((time.perf_counter() - secondary_started) * 1000)),
                            }
                        )
                        return finish(
                            result,
                            self.settings.secondary_llm_provider,
                            self.settings.secondary_llm_model or self.settings.llm_model,
                            "success",
                        )

            try:
                local_started = time.perf_counter()
                result = local_call()
            except Exception as local_error:
                return finish(None, "Local deterministic", self.local_model_name, "failed", local_error)
            attempts.append(
                {
                    "provider": "Local deterministic",
                    "model": self.local_model_name,
                    "status": "success",
                    "latency_ms": max(1, int((time.perf_counter() - local_started) * 1000)),
                }
            )
            return finish(result, "Local deterministic", self.local_model_name, "local_fallback")

        attempts.append(
            {
                "provider": self.settings.openai_provider,
                "model": self.settings.llm_model,
                "status": "success",
                "latency_ms": max(1, int((time.perf_counter() - primary_started) * 1000)),
            }
        )
        return finish(result, self.settings.openai_provider, self.settings.llm_model, "success")

    @staticmethod
    def _is_transient_error(error: Exception) -> bool:
        if isinstance(
            error,
            (TimeoutError, ConnectionError, APITimeoutError, APIConnectionError, RateLimitError, InternalServerError),
        ):
            return True
        return isinstance(error, APIStatusError) and (
            error.status_code in {408, 409, 425, 429} or error.status_code >= 500
        )

    # ------------------------------------------------------------------
    # Live OpenAI implementations (Structured Outputs & Tool Calling)
    # ------------------------------------------------------------------

    def _plan_with_openai(
        self,
        task: str,
        client: OpenAI | None = None,
        model: str | None = None,
    ) -> ExecutionPlan:
        client = client or self._client
        assert client is not None
        completion = client.beta.chat.completions.parse(
            model=model or self.settings.llm_model,
            temperature=0.1,
            messages=[
                {"role": "system", "content": PLANNING_SYSTEM_PROMPT},
                {"role": "user", "content": f"User task: {task}"},
            ],
            response_format=ExecutionPlan,
        )
        plan = completion.choices[0].message.parsed
        if plan is None:
            raise ValueError("LLM returned empty structured plan.")

        # Enforce safety policy: mutating tools always require approval
        sanitized_steps: list[PlannedStep] = []
        for idx, s in enumerate(plan.steps, start=1):
            tool = self.registry.get(s.tool_name)
            requires_approval = bool(tool.requires_approval) if tool else s.requires_approval
            sanitized_steps.append(
                s.model_copy(
                    update={
                        "step_number": idx,
                        "requires_approval": requires_approval,
                    }
                )
            )
        return plan.model_copy(update={"steps": sanitized_steps})

    def _resolve_args_with_openai(
        self,
        task: str,
        step: StepRecord,
        prior_steps: list[StepRecord],
        client: OpenAI | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        client = client or self._client
        assert client is not None
        prior_context = [
            {
                "step_number": s.step_number,
                "tool_name": s.tool_name,
                "status": s.status,
                "output_data": s.output_data,
                "error": s.error,
            }
            for s in prior_steps
        ]
        user_prompt = json.dumps(
            {
                "user_task": task,
                "current_step": {
                    "step_number": step.step_number,
                    "title": step.title,
                    "description": step.description,
                    "tool_name": step.tool_name,
                    "initial_planned_args": step.input_args,
                },
                "completed_prior_steps": prior_context,
            },
            indent=2,
        )
        response = client.chat.completions.create(
            model=model or self.settings.llm_model,
            temperature=0.0,
            messages=[
                {"role": "system", "content": TOOL_CALL_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            tools=self.registry.openai_tools(),
            tool_choice={"type": "function", "function": {"name": step.tool_name}},
        )
        tool_calls = response.choices[0].message.tool_calls or []
        if not tool_calls:
            return step.input_args
        raw_json = tool_calls[0].function.arguments
        parsed = json.loads(raw_json)
        return parsed if isinstance(parsed, dict) else step.input_args

    def _synthesize_with_openai(
        self,
        task: str,
        steps: list[StepRecord],
        run_error: str | None,
        client: OpenAI | None = None,
        model: str | None = None,
    ) -> FinalResult:
        client = client or self._client
        assert client is not None
        step_snapshot = [
            {
                "step_number": s.step_number,
                "title": s.title,
                "tool_name": s.tool_name,
                "status": s.status,
                "approval_status": s.approval_status,
                "input_args": s.input_args,
                "output_data": s.output_data,
                "error": s.error,
            }
            for s in steps
        ]
        completion = client.beta.chat.completions.parse(
            model=model or self.settings.llm_model,
            temperature=0.1,
            messages=[
                {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "user_task": task,
                            "run_error": run_error,
                            "step_results": step_snapshot,
                        },
                        indent=2,
                    ),
                },
            ],
            response_format=FinalResult,
        )
        parsed = completion.choices[0].message.parsed
        if parsed is None:
            raise ValueError("LLM returned empty synthesis.")
        return parsed.model_copy(update={"grounded_in_tools": True})

    # ------------------------------------------------------------------
    # Deterministic Local Engine (Zero-dependency fallback / demo mode)
    # ------------------------------------------------------------------

    def _extract_customer_query(self, task: str) -> str:
        lower = task.lower()
        for cust in MOCK_CUSTOMERS:
            if cust["name"].lower() in lower or cust["customer_id"].lower() in lower:
                return cust["name"]
            first_word = cust["name"].split()[0].lower()
            if len(first_word) > 3 and first_word in lower:
                return cust["name"]

        # Look for capitalized multi-word entity or "customer <Name>" pattern
        match = re.search(
            r"(?:customer|account|company|for)\s+([A-Z][A-Za-z0-9&\.-]+(?:\s+[A-Z][A-Za-z0-9&\.-]+)?)",
            task,
        )
        if match:
            return match.group(1).strip(" .,")
        return "Acme Corp"

    def _plan_locally(self, task: str) -> ExecutionPlan:
        lower = task.lower()
        customer_query = self._extract_customer_query(task)

        wants_crm = any(
            kw in lower
            for kw in [
                "customer",
                "crm",
                "issue",
                "ticket",
                "support",
                "account",
                "health",
                "renewal",
                "acme",
                "northstar",
                "vanguard",
                "helios",
                "cust-",
            ]
        )
        wants_docs = any(
            kw in lower
            for kw in [
                "policy",
                "playbook",
                "sla",
                "doc",
                "guide",
                "runbook",
                "sop",
                "compliance",
                "credit",
                "escalation",
                "troubleshoot",
                "hipaa",
                "saml",
                "sso",
                "webhook",
                "summary",
                "follow-up",
                "follow up",
            ]
        )
        wants_task = any(
            kw in lower
            for kw in [
                "create a task",
                "create task",
                "create a follow-up",
                "create follow-up",
                "follow-up task",
                "followup task",
                "assign",
                "schedule",
                "escalate",
                "log a task",
                "open a task",
                "action item",
                "task for",
            ]
        )

        # Ensure at least one read step if the prompt is very general
        if not wants_crm and not wants_docs and not wants_task:
            wants_crm = True
            wants_docs = True

        steps: list[PlannedStep] = []
        step_num = 1

        if wants_crm:
            steps.append(
                PlannedStep(
                    step_number=step_num,
                    title=f"Retrieve CRM Profile & Issues for {customer_query}",
                    description=(
                        f"Look up '{customer_query}' in the CRM to verify account tier, health score, "
                        "recent activity, and open support tickets."
                    ),
                    tool_name="crm_lookup",
                    expected_output="Customer profile JSON with ARR, health status, and recent support issues.",
                    is_critical=True,
                    requires_approval=False,
                    planned_args={
                        "query": customer_query,
                        "include_issues": True,
                        "include_activity": True,
                    },
                )
            )
            step_num += 1

        if wants_docs:
            doc_query = self._derive_doc_query(task)
            steps.append(
                PlannedStep(
                    step_number=step_num,
                    title="Search Relevant Playbooks & SLA Policies",
                    description=(
                        "Search internal business documents for applicable SLA rules, troubleshooting runbooks, "
                        "or escalation procedures."
                    ),
                    tool_name="doc_search",
                    expected_output="Ranked list of matching internal playbooks and remediation guidance.",
                    is_critical=not wants_crm,
                    requires_approval=False,
                    planned_args={"query": doc_query, "top_k": 3},
                )
            )
            step_num += 1

        if wants_task:
            steps.append(
                PlannedStep(
                    step_number=step_num,
                    title="Create Tracked Follow-Up Task",
                    description=(
                        "Create an actionable follow-up task assigned to the account owner based on "
                        "the customer findings and policy guidance. Requires human approval."
                    ),
                    tool_name="task_creator",
                    expected_output="Confirmed task ID (TASK-XXXX), assignee, priority, and due date.",
                    is_critical=True,
                    requires_approval=True,
                    planned_args={
                        "title": f"Follow up with {customer_query} on open items",
                        "description": f"Execute follow-up workflow for task: {task}",
                        "priority": "high",
                        "assignee": "Account Owner",
                    },
                )
            )

        return ExecutionPlan(
            goal_summary=f"Execute structured workflow for: {task[:120]}",
            reasoning=(
                "Selected read-only intelligence gathering tools first to establish grounded context, "
                + (
                    "followed by a human-gated task creation step."
                    if wants_task
                    else "and prepare an executive follow-up summary."
                )
            ),
            steps=steps,
        )

    @staticmethod
    def _derive_doc_query(task: str) -> str:
        lower = task.lower()
        keywords: list[str] = []
        for token in [
            "sso",
            "saml",
            "sla",
            "escalation",
            "webhook",
            "hipaa",
            "soc2",
            "audit",
            "credit",
            "billing",
            "renewal",
            "at-risk",
            "support",
            "timeout",
        ]:
            if token in lower:
                keywords.append(token)
        if not keywords:
            return "SLA escalation at-risk account follow-up"
        return " ".join(keywords)

    def _resolve_args_locally(
        self,
        task: str,
        step: StepRecord,
        prior_steps: list[StepRecord],
    ) -> dict[str, Any]:
        crm_data = next(
            (s.output_data for s in prior_steps if s.tool_name == "crm_lookup" and s.status == "completed" and s.output_data),
            None,
        )
        doc_data = next(
            (s.output_data for s in prior_steps if s.tool_name == "doc_search" and s.status == "completed" and s.output_data),
            None,
        )

        if step.tool_name == "doc_search":
            # Enrich doc search keywords from actual CRM open issues if available
            query_terms: list[str] = []
            base_query = str(step.input_args.get("query", "")).strip()
            if base_query:
                query_terms.append(base_query)
            if crm_data:
                for issue in crm_data.get("support_issues", []):
                    if issue.get("status") != "Resolved":
                        query_terms.append(issue.get("title", ""))
                if crm_data.get("health_status") in {"At Risk", "Critical"}:
                    query_terms.append("at risk renewal playbook")
            combined = " ".join(query_terms).strip() or "SLA escalation playbook"
            return {
                "query": combined[:180],
                "top_k": int(step.input_args.get("top_k", 3)),
            }

        if step.tool_name == "task_creator":
            if crm_data:
                cust_name = crm_data.get("name", "Customer")
                cust_id = crm_data.get("customer_id")
                owner = crm_data.get("account_owner", "Customer Success")
                open_issues = [
                    i for i in crm_data.get("support_issues", []) if i.get("status") != "Resolved"
                ]
                issue_summary = ", ".join(
                    f"{i['ticket_id']} ({i['severity']}: {i['title']})" for i in open_issues
                ) or "general account check-in"
                has_p1 = any("P1" in str(i.get("severity", "")) for i in open_issues)
                priority = "urgent" if has_p1 or crm_data.get("health_status") == "Critical" else "high"

                doc_titles = ""
                if doc_data and doc_data.get("documents"):
                    doc_titles = " Reference playbooks: " + "; ".join(
                        f"{d['doc_id']} {d['title']}" for d in doc_data["documents"][:2]
                    ) + "."

                return {
                    "title": f"[{cust_name}] Follow up on {len(open_issues)} open issue(s) & health review",
                    "description": (
                        f"Account {cust_name} ({cust_id}, Health: {crm_data.get('health_score')}/100 "
                        f"{crm_data.get('health_status')}). Active issues: {issue_summary}.{doc_titles}"
                    ),
                    "priority": priority,
                    "assignee": owner,
                    "customer_id": cust_id,
                    "customer_name": cust_name,
                }
            return dict(step.input_args)

        return dict(step.input_args)

    def _synthesize_locally(
        self,
        task: str,
        steps: list[StepRecord],
        run_error: str | None,
    ) -> FinalResult:
        completed = [s for s in steps if s.status == "completed"]
        failed = [s for s in steps if s.status == "failed"]
        skipped = [s for s in steps if s.status == "skipped"]

        completed_actions: list[str] = []
        failed_actions: list[str] = []
        skipped_actions: list[str] = []
        recommendations: list[str] = []
        summary_parts: list[str] = []

        crm_out = None
        doc_out = None
        task_out = None

        for step in completed:
            out = step.output_data or {}
            if step.tool_name == "crm_lookup":
                crm_out = out
                completed_actions.append(
                    f"Retrieved CRM profile for {out.get('name')} ({out.get('customer_id')}) — "
                    f"Health {out.get('health_score')}/100 ({out.get('health_status')}), "
                    f"{out.get('open_issue_count', 0)} open issue(s)."
                )
            elif step.tool_name == "doc_search":
                doc_out = out
                docs = out.get("documents", [])
                completed_actions.append(
                    f"Searched internal documents for '{out.get('query')}' and found {len(docs)} relevant playbook(s)."
                )
            elif step.tool_name == "task_creator":
                task_out = out
                completed_actions.append(
                    f"Created follow-up task {out.get('task_id')} assigned to {out.get('assignee')} "
                    f"(Priority: {out.get('priority')}, Due: {out.get('due_date')})."
                )

        for step in failed:
            failed_actions.append(
                f"Step {step.step_number} ({step.tool_name}) failed: {step.error or 'Unknown error'}"
            )

        for step in skipped:
            skipped_actions.append(
                f"Step {step.step_number} ({step.title}) skipped because an earlier critical step failed."
            )

        if crm_out:
            open_issues = [
                i for i in crm_out.get("support_issues", []) if i.get("status") != "Resolved"
            ]
            issue_str = (
                "; ".join(f"{i['ticket_id']} [{i['severity']}] {i['title']}" for i in open_issues)
                if open_issues
                else "No open support issues"
            )
            summary_parts.append(
                f"**{crm_out['name']}** (`{crm_out['customer_id']}`, {crm_out['tier']} tier, "
                f"${crm_out['arr_usd']:,} ARR) has a health score of **{crm_out['health_score']}/100 ({crm_out['health_status']})** "
                f"and is owned by {crm_out['account_owner']}. Active support issues: {issue_str}."
            )
            if open_issues:
                recommendations.append(
                    f"Coordinate with {crm_out['account_owner']} and engineering on {open_issues[0]['ticket_id']} "
                    f"and brief {crm_out['primary_contact']['name']} ({crm_out['primary_contact']['email']})."
                )

        if doc_out and doc_out.get("documents"):
            top_doc = doc_out["documents"][0]
            summary_parts.append(
                f"Matched internal guidance from **{top_doc['title']}** (`{top_doc['doc_id']}`): "
                f"{top_doc['snippet']}"
            )
            recommendations.append(f"Follow {top_doc['doc_id']} ({top_doc['title']}) during customer outreach.")

        if task_out:
            summary_parts.append(
                f"Follow-up task **`{task_out['task_id']}`** was approved and created for **{task_out['assignee']}** "
                f"(priority `{task_out['priority']}`, due `{task_out['due_date']}`)."
            )

        if failed:
            summary_parts.append(
                f"Workflow halted or finished with {len(failed)} failed step(s): "
                + "; ".join(failed_actions)
            )
            if not recommendations:
                recommendations.append("Review the failed step details in the Execution Trace and verify inputs.")
        elif run_error and not summary_parts:
            summary_parts.append(f"Workflow did not complete: {run_error}")

        if not summary_parts:
            summary_parts.append("No tool outputs were produced during this run.")

        return FinalResult(
            summary="\n\n".join(summary_parts),
            completed_actions=completed_actions,
            failed_actions=failed_actions,
            skipped_actions=skipped_actions,
            recommendations=recommendations,
            grounded_in_tools=True,
        )
