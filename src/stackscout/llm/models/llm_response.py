from pydantic import BaseModel, Field

from stackscout.llm.models.token_usage import TokenUsage
from stackscout.tools.models.tool_call import ToolCall


class LLMResponse(BaseModel):
    content: str | None
    finish_reason: str | None
    model: str
    usage: TokenUsage | None
    latency_ms: float
    ttft_ms: float | None
    tool_calls: list[ToolCall] = Field(default_factory=list)
