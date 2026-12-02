from typing import Any

from pydantic import BaseModel

class ToolCall(BaseModel):
    tool_call_id: str
    tool_name: str
    arguments: dict[str, Any] | None = None