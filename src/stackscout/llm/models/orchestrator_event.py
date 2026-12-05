from dataclasses import dataclass
from typing import Literal

from stackscout.llm.models.llm_response import LLMResponse
from stackscout.tools.models.tool_error import ToolError


@dataclass
class OrchestratorEvent:
    event_type: Literal["text_delta", "completed", "error", "rate_limit", "timed_out"]
    text_delta: str | None = None
    response: LLMResponse | None = None
    error: str | None = None
    rate_limit: ToolError | None = None
    notice: str | None = None
