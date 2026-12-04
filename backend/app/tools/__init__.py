from __future__ import annotations

from ..schemas import ToolName
from .base import BaseTool
from .crm_lookup import CrmLookupTool
from .doc_search import DocSearchTool
from .task_creator import TaskCreatorTool


class ToolRegistry:
    def __init__(self) -> None:
        tools: list[BaseTool] = [
            CrmLookupTool(),
            DocSearchTool(),
            TaskCreatorTool(),
        ]
        self._tools: dict[ToolName, BaseTool] = {tool.name: tool for tool in tools}

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)  # type: ignore[arg-type]

    def all(self) -> list[BaseTool]:
        return list(self._tools.values())

    def openai_tools(self) -> list[dict]:
        return [tool.to_openai_tool() for tool in self._tools.values()]
