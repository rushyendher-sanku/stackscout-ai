from typing import Literal

from pydantic import BaseModel

class ConversationMessage(BaseModel):
    content: str
    role: Literal["system", "user", "assistant", "tool"]