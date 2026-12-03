from typing import Literal

from pydantic import BaseModel

class ConversationMessage(BaseModel):
    content: str | None
    role: Literal["system", "user", "assistant", "tool"]
    tool_call_id: str | None = None
    tool_calls: list[dict] | None = None
