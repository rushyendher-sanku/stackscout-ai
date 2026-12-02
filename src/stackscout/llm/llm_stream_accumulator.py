from stackscout.llm.models.llm_response import LLMResponse
from stackscout.llm.models.llm_stream_event import LLMStreamEvent

import time


class LLMStreamAccumulator:
    def __init__(self, model: str):
        self.text_fragments: list[str] = []
        self.usage = None
        self.completed = False
        self.finish_reason = None
        self.start_time = time.perf_counter()
        self.first_token_time = None
        self.end_time = None
        self.model_name = model

    def add_event(self, llm_event: LLMStreamEvent):
        event_type = llm_event.event_type
        if event_type == "text_delta":
            if not self.first_token_time:
                self.first_token_time = time.perf_counter()
            if llm_event.content:
                self.text_fragments.append(llm_event.content)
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
            )
        )