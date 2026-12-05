import time
from asyncio import Lock, get_running_loop, timeout_at
from collections.abc import AsyncGenerator
from contextlib import aclosing

from stackscout.config import INTERACTION_TIMEOUT_SECONDS, MAX_CONVERSATION_TURNS, MAX_USER_INPUT_CHARS
from stackscout.llm.conversation import Conversation
from stackscout.llm.llm_stream_accumulator import LLMStreamAccumulator
from stackscout.llm.models.orchestrator_event import OrchestratorEvent
from stackscout.llm.openrouter_client import OpenRouterClient
from stackscout.models.errors import InteractionTimedOut
from stackscout.models.ratelimit import RateLimitError
from stackscout.tools.dispatcher import ToolDispatcher
from stackscout.tools.models.tool_error import ToolError
from stackscout.tools.registry import ToolRegistry

MAX_TOOL_CALLS = 10
_HISTORY_LIMIT_NOTICE = (
    f"This conversation has reached its {MAX_CONVERSATION_TURNS:,}-turn limit. "
    "Enter /reset to start a new conversation."
)


class Orchestrator:
    def __init__(
        self,
        llm_client: OpenRouterClient,
        tool_dispatcher: ToolDispatcher,
        conversation: Conversation,
        tool_registry: ToolRegistry,
        *,
        interaction_timeout: float = INTERACTION_TIMEOUT_SECONDS,
    ):
        self.llm_client = llm_client
        self.tool_dispatcher = tool_dispatcher
        self.conversation = conversation
        self.tool_registry = tool_registry
        self.interaction_timeout = interaction_timeout
        self._run_lock = Lock()

    async def reset_conversation(self) -> None:
        async with self._run_lock:
            self.conversation.reset_conversations()

    async def run(self, user_input: str) -> AsyncGenerator[OrchestratorEvent, None]:
        loop = get_running_loop()
        deadline = loop.time() + self.interaction_timeout

        try:
            async with aclosing(self._run_interaction(user_input, deadline)) as events:
                while True:
                    if loop.time() >= deadline:
                        raise InteractionTimedOut
                    # Keep the timeout out of the caller's work between events.
                    async with timeout_at(deadline):
                        event = await anext(events, None)
                    if event is None:
                        return
                    yield event
                    if event.event_type == "completed":
                        return
        except TimeoutError:
            yield OrchestratorEvent("timed_out")

    async def _run_interaction(
        self, user_input: str, deadline: float
    ) -> AsyncGenerator[OrchestratorEvent, None]:
        try:
            async with self._run_lock:
                if len(user_input) > MAX_USER_INPUT_CHARS:
                    raise ValueError(f"Your query must be {MAX_USER_INPUT_CHARS:,} characters or fewer.")
                if self.conversation.user_turn_count() >= MAX_CONVERSATION_TURNS:
                    raise ValueError(_HISTORY_LIMIT_NOTICE)

                model = self.llm_client.model
                if not model:
                    raise ValueError("model is not set")

                start_time = time.perf_counter()
                ttft_ms = None
                with self.conversation.rollback_on_error():
                    self.conversation.add_user_conversation(user_input.strip())
                    tools = self.tool_registry.get_tool_definitions()
                    remaining_tool_calls = MAX_TOOL_CALLS

                    while True:
                        accumulator = LLMStreamAccumulator(model)
                        async with aclosing(self.llm_client.stream(
                            self.conversation.get_conversations(),
                            tools=tools if remaining_tool_calls else None,
                        )) as stream:
                            async for event in stream:
                                accumulator.add_event(event)
                                if ttft_ms is None and accumulator.first_token_time is not None:
                                    ttft_ms = (accumulator.first_token_time - start_time) * 1000
                                if event.event_type == "text_delta" and event.content:
                                    yield OrchestratorEvent("text_delta", text_delta=event.content)

                        response = accumulator.build_response()
                        if get_running_loop().time() >= deadline:
                            raise InteractionTimedOut
                        if not response.tool_calls:
                            self.conversation.add_assistant_conversation(response.content)
                            break

                        if len(response.tool_calls) > remaining_tool_calls:
                            raise RuntimeError(f"Interaction exceeded the limit of {MAX_TOOL_CALLS} tool calls")
                        remaining_tool_calls -= len(response.tool_calls)

                        self.conversation.add_assistant_tool_call_conversation(response.tool_calls, response.content or None)
                        results = await self.tool_dispatcher.dispatch(response.tool_calls)
                        for result in results:
                            self.conversation.add_tool_message(result.model_dump_json(), result.tool_call_id)
                            if result.error is not None and result.error.error_code == "RATE_LIMITED":
                                yield OrchestratorEvent("rate_limit", rate_limit=result.error)

                    response.latency_ms = (time.perf_counter() - start_time) * 1000
                    response.ttft_ms = ttft_ms
                    history_full = self.conversation.user_turn_count() >= MAX_CONVERSATION_TURNS
        except InteractionTimedOut:
            raise
        except RateLimitError as error:
            yield OrchestratorEvent("rate_limit", rate_limit=ToolError.from_rate_limit(error))
            return
        except Exception as error:
            yield OrchestratorEvent("error", error=str(error))
            return

        yield OrchestratorEvent(
            "completed", response=response, notice=_HISTORY_LIMIT_NOTICE if history_full else None
        )
