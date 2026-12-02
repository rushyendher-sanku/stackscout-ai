from pydantic import BaseModel

from stackscout.llm.models.token_usage import TokenUsage


class LLMStreamEvent(BaseModel):
    event_type: str
    content: str | None
    finish_reason: str | None
    usage: TokenUsage | None