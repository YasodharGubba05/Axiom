from __future__ import annotations

import re
import time
from typing import Any

from pydantic import BaseModel, Field

from ..data.mock_data import MOCK_DOCUMENTS
from .base import BaseTool, ToolContext


class DocSearchInput(BaseModel):
    query: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Search keywords or phrase (e.g. 'SAML SSO timeout SLA escalation').",
    )
    category: str | None = Field(
        default=None,
        description="Optional document category filter (e.g. 'Support Operations', 'Customer Success').",
    )
    top_k: int = Field(
        default=3,
        ge=1,
        le=5,
        description="Maximum number of matching documents to return.",
    )


class DocSearchTool(BaseTool):
    name = "doc_search"
    display_name = "Document Search"
    description = (
        "Search internal business playbooks, SLA policies, troubleshooting runbooks, "
        "and compliance SOPs."
    )
    requires_approval = False
    mutates_data = False
    input_model = DocSearchInput

    def execute(self, args: DocSearchInput, ctx: ToolContext) -> dict[str, Any]:
        time.sleep(0.22)

        tokens = [t for t in re.findall(r"[a-z0-9]+", args.query.lower()) if len(t) >= 2]
        scored: list[tuple[int, dict[str, Any]]] = []

        for doc in MOCK_DOCUMENTS:
            if args.category and args.category.strip().lower() not in doc["category"].lower():
                continue

            title_lower = doc["title"].lower()
            content_lower = doc["content"].lower()
            tags_lower = " ".join(doc["tags"]).lower()

            score = 0
            for tok in tokens:
                if tok in title_lower:
                    score += 4
                if tok in tags_lower:
                    score += 3
                if tok in content_lower:
                    score += 2

            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda item: item[0], reverse=True)
        top_docs = scored[: args.top_k]

        return {
            "query": args.query,
            "total_matches": len(scored),
            "documents": [
                {
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "category": doc["category"],
                    "relevance_score": score,
                    "updated_at": doc["updated_at"],
                    "snippet": doc["content"],
                }
                for score, doc in top_docs
            ],
        }
