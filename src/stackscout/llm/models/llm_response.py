from pydantic import BaseModel

from stackscout.llm.models.token_usage import TokenUsage


class LLMResponse(BaseModel):
    content: str | None
    finish_reason: str | None
    model: str
    usage: TokenUsage | None
    latency_ms: float
    ttft_ms: float | None
