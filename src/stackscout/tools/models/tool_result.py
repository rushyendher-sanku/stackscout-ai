from pydantic import BaseModel
from typing import Any

from stackscout.tools.models.tool_error import ToolError


class ToolResult(BaseModel):
    tool_name: str
    tool_call_id: str
    success: bool
    data: Any | None = None
    error: ToolError | None = None
