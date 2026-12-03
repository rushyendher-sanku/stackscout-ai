from pydantic import BaseModel

from stackscout.llm.models.token_usage import TokenUsage
from stackscout.tools.models.tool_call_delta import ToolCallDelta


class LLMStreamEvent(BaseModel):
    event_type: str
    content: str | None
    finish_reason: str | None
    usage: TokenUsage | None
    tool_call_delta: ToolCallDelta | None = None