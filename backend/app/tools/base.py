from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ValidationError

from ..schemas import ToolName

if TYPE_CHECKING:
    from ..db import Database


class ToolError(Exception):
    """Base error for tool execution."""

    def __init__(self, message: str, *, retryable: bool = False, error_type: str = "ToolError") -> None:
        super().__init__(message)
        self.message = message
        self.retryable = retryable
        self.error_type = error_type


class ToolValidationError(ToolError):
    def __init__(self, message: str) -> None:
        super().__init__(message, retryable=False, error_type="ValidationError")


class TransientToolError(ToolError):
    def __init__(self, message: str) -> None:
        super().__init__(message, retryable=True, error_type="TransientError")


class PermanentToolError(ToolError):
    def __init__(self, message: str) -> None:
        super().__init__(message, retryable=False, error_type="NotFoundOrPermanentError")


@dataclass(frozen=True)
class ToolContext:
    run_id: str
    attempt_number: int
    simulate_transient_failure: bool
    db: Database


class BaseTool(ABC):
    name: ToolName
    display_name: str
    description: str
    requires_approval: bool = False
    mutates_data: bool = False
    input_model: type[BaseModel]

    def json_schema(self) -> dict[str, Any]:
        return self.input_model.model_json_schema()

    def to_openai_tool(self) -> dict[str, Any]:
        schema = self.json_schema()
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": schema.get("properties", {}),
                    "required": schema.get("required", []),
                    "additionalProperties": False,
                },
            },
        }

    def validate_args(self, raw_args: dict[str, Any]) -> BaseModel:
        if not isinstance(raw_args, dict):
            raise ToolValidationError("Tool arguments must be a JSON object.")
        try:
            return self.input_model.model_validate(raw_args)
        except ValidationError as exc:
            details = "; ".join(
                f"{'.'.join(str(loc) for loc in err['loc']) or 'input'}: {err['msg']}"
                for err in exc.errors()
            )
            raise ToolValidationError(f"Invalid arguments for '{self.name}': {details}") from exc

    def validate_and_run(self, raw_args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
        validated = self.validate_args(raw_args)
        return self.execute(validated, ctx)

    @abstractmethod
    def execute(self, args: BaseModel, ctx: ToolContext) -> dict[str, Any]:
        raise NotImplementedError
