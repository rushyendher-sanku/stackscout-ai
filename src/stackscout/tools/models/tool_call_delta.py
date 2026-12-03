from pydantic import BaseModel


class ToolCallDelta(BaseModel):
    index: int
    tool_call_id: str | None = None
    name: str | None = None
    arguments_delta: str | None = None
