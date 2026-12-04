from __future__ import annotations

import pytest

from app.db import Database
from app.tools.base import PermanentToolError, ToolContext, ToolValidationError, TransientToolError
from app.tools.crm_lookup import CrmLookupTool
from app.tools.doc_search import DocSearchTool
from app.tools.task_creator import TaskCreatorTool


@pytest.fixture()
def temp_db(tmp_path):
    return Database(str(tmp_path / "test.db"))


def test_crm_lookup_finds_acme(temp_db):
    tool = CrmLookupTool()
    ctx = ToolContext(run_id="run_test", attempt_number=1, simulate_transient_failure=False, db=temp_db)
    result = tool.validate_and_run({"query": "Acme Corp"}, ctx)
    assert result["customer_id"] == "CUST-101"
    assert result["name"] == "Acme Corp"
    assert len(result["support_issues"]) == 3
    assert result["open_issue_count"] == 2


def test_crm_lookup_transient_failure_then_succeeds(temp_db):
    tool = CrmLookupTool()
    ctx1 = ToolContext(run_id="run_test", attempt_number=1, simulate_transient_failure=True, db=temp_db)
    with pytest.raises(TransientToolError):
        tool.validate_and_run({"query": "Acme Corp"}, ctx1)

    ctx2 = ToolContext(run_id="run_test", attempt_number=2, simulate_transient_failure=True, db=temp_db)
    result = tool.validate_and_run({"query": "Acme Corp"}, ctx2)
    assert result["customer_id"] == "CUST-101"


def test_crm_lookup_not_found_and_validation_error(temp_db):
    tool = CrmLookupTool()
    ctx = ToolContext(run_id="run_test", attempt_number=1, simulate_transient_failure=False, db=temp_db)
    with pytest.raises(ToolValidationError):
        tool.validate_and_run({"query": "A"}, ctx)

    with pytest.raises(PermanentToolError):
        tool.validate_and_run({"query": "NonExistent Corp"}, ctx)


def test_doc_search_ranks_relevant_docs(temp_db):
    tool = DocSearchTool()
    ctx = ToolContext(run_id="run_test", attempt_number=1, simulate_transient_failure=False, db=temp_db)
    result = tool.validate_and_run({"query": "SAML SSO 504 timeout", "top_k": 2}, ctx)
    assert result["total_matches"] >= 1
    assert result["documents"][0]["doc_id"] == "DOC-202"


def test_task_creator_persists_task(temp_db):
    tool = TaskCreatorTool()
    ctx = ToolContext(run_id="run_test", attempt_number=1, simulate_transient_failure=False, db=temp_db)
    result = tool.validate_and_run(
        {
            "title": "Follow up on Acme SSO P1",
            "description": "Coordinate with Tier-3 SRE and update Jordan Alvarez.",
            "priority": "urgent",
            "assignee": "Sarah Chen",
            "customer_id": "CUST-101",
            "customer_name": "Acme Corp",
        },
        ctx,
    )
    assert result["task_id"].startswith("TASK-")
    tasks = temp_db.list_created_tasks()
    assert len(tasks) == 1
    assert tasks[0].task_id == result["task_id"]
