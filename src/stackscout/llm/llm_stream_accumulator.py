import json
import time

from stackscout.llm.models.llm_response import LLMResponse
from stackscout.llm.models.llm_stream_event import LLMStreamEvent
from stackscout.tools.models.tool_call import ToolCall
from stackscout.tools.models.tool_call_delta import ToolCallDelta


class LLMStreamAccumulator:
    def __init__(self, model: str):
        self.text_fragments: list[str] = []
        self.tool_call_deltas: dict[int, list[ToolCallDelta]] = {}
        self.usage = None
        self.completed = False
        self.finish_reason = None
        self.start_time = time.perf_counter()
        self.first_token_time = None
        self.end_time = None
        self.model_name = model

    def add_event(self, llm_event: LLMStreamEvent):
        event_type = llm_event.event_type
        if event_type in ("text_delta", "tool_call_delta") and self.first_token_time is None:
            self.first_token_time = time.perf_counter()

        if event_type == "text_delta":
            if llm_event.content:
                self.text_fragments.append(llm_event.content)
        elif event_type == "tool_call_delta" and llm_event.tool_call_delta is not None:
            delta = llm_event.tool_call_delta
            self.tool_call_deltas.setdefault(delta.index, []).append(delta)
        elif event_type == "usage":
            self.usage = llm_event.usage
        elif event_type == "completed":
            self.end_time = time.perf_counter()
            self.completed = True
        elif event_type == "finish":
            self.finish_reason = llm_event.finish_reason

    def build_response(self) -> LLMResponse:
        if not self.completed:
            raise RuntimeError("Cannot build response from an incomplete stream")
        if self.finish_reason == "length":
            raise RuntimeError("The model reached its output token limit. The response is incomplete.")
        return LLMResponse(
            content="".join(self.text_fragments),
            finish_reason=self.finish_reason,
            usage=self.usage,
            model=self.model_name,
            latency_ms=(self.end_time - self.start_time) * 1000,
            ttft_ms=(
                (self.first_token_time - self.start_time) * 1000
                if self.first_token_time is not None
                else None
            ),
            tool_calls=self._build_tool_calls(),
        )

    def _build_tool_calls(self) -> list[ToolCall]:
        tool_calls = []
        for index, deltas in sorted(self.tool_call_deltas.items()):
            tool_call_id = next((delta.tool_call_id for delta in deltas if delta.tool_call_id), None)
            name = next((delta.name for delta in deltas if delta.name), None)
            if tool_call_id is None or name is None:
                raise RuntimeError(f"Tool call at index {index} is missing its ID or name")

            raw_arguments = "".join(delta.arguments_delta or "" for delta in deltas)
            arguments = None
            if raw_arguments:
                try:
                    arguments = json.loads(raw_arguments)
                except json.JSONDecodeError as error:
                    raise RuntimeError(f"Tool call at index {index} has invalid JSON arguments") from error
                if not isinstance(arguments, dict):
                    raise RuntimeError(f"Tool call at index {index} arguments must be a JSON object")

            tool_calls.append(ToolCall(tool_call_id=tool_call_id, tool_name=name, arguments=arguments))
        return tool_calls
