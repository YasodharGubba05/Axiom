from __future__ import annotations

import time
from typing import Any

from pydantic import BaseModel, Field

from ..data.mock_data import MOCK_CUSTOMERS
from .base import BaseTool, PermanentToolError, ToolContext, TransientToolError


class CrmLookupInput(BaseModel):
    query: str = Field(
        ...,
        min_length=2,
        max_length=120,
        description="Customer name, customer ID (e.g. CUST-101), or company domain.",
    )
    include_issues: bool = Field(
        default=True,
        description="Include recent support tickets and severity details.",
    )
    include_activity: bool = Field(
        default=True,
        description="Include recent account activity timeline.",
    )


class CrmLookupTool(BaseTool):
    name = "crm_lookup"
    display_name = "CRM Lookup"
    description = (
        "Retrieve customer profile, account health, ARR, renewal date, recent activity, "
        "and recent support issues from the CRM."
    )
    requires_approval = False
    mutates_data = False
    input_model = CrmLookupInput

    def execute(self, args: CrmLookupInput, ctx: ToolContext) -> dict[str, Any]:
        # Brief simulated I/O latency for realistic timeline progress
        time.sleep(0.25)

        if ctx.simulate_transient_failure and ctx.attempt_number == 1:
            raise TransientToolError(
                "CRM API rate-limit / upstream 504 timeout on initial attempt. Retrying automatically."
            )

        needle = args.query.strip().lower()
        match = None
        for customer in MOCK_CUSTOMERS:
            haystack = " ".join(
                [
                    customer["customer_id"],
                    customer["name"],
                    customer["domain"],
                    customer["account_owner"],
                ]
            ).lower()
            if needle in haystack or customer["name"].lower() in needle:
                match = customer
                break

        if not match:
            available = ", ".join(f"{c['name']} ({c['customer_id']})" for c in MOCK_CUSTOMERS)
            raise PermanentToolError(
                f"Customer '{args.query}' was not found in CRM. Known accounts: {available}."
            )

        result: dict[str, Any] = {
            "customer_id": match["customer_id"],
            "name": match["name"],
            "domain": match["domain"],
            "tier": match["tier"],
            "arr_usd": match["arr_usd"],
            "account_owner": match["account_owner"],
            "health_score": match["health_score"],
            "health_status": match["health_status"],
            "renewal_date": match["renewal_date"],
            "primary_contact": match["primary_contact"],
        }
        if args.include_issues:
            result["support_issues"] = match["support_issues"]
            result["open_issue_count"] = sum(
                1 for issue in match["support_issues"] if issue["status"] != "Resolved"
            )
        if args.include_activity:
            result["recent_activity"] = match["recent_activity"]

        return result
