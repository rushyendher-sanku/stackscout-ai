from dataclasses import dataclass
from typing import Literal

from stackscout.llm.models.llm_response import LLMResponse


@dataclass
class OrchestratorEvent:
    event_type: Literal["text_delta", "completed", "error"]
    text_delta: str | None = None
    response: LLMResponse | None = None
    error: str | None = None