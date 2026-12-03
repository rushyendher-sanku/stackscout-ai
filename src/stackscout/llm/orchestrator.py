import time
from asyncio import Lock
from collections.abc import AsyncGenerator
from contextlib import aclosing

from stackscout.llm.conversation import Conversation
from stackscout.llm.llm_stream_accumulator import LLMStreamAccumulator
from stackscout.llm.models.orchestrator_event import OrchestratorEvent
from stackscout.llm.openrouter_client import OpenRouterClient
from stackscout.tools.dispatcher import ToolDispatcher
from stackscout.tools.registry import ToolRegistry

MAX_TOOL_CALLS = 10


class Orchestrator:
    def __init__(
        self,
        llm_client: OpenRouterClient,
        tool_dispatcher: ToolDispatcher,
        conversation: Conversation,
        tool_registry: ToolRegistry,
    ):
        self.llm_client = llm_client
        self.tool_dispatcher = tool_dispatcher
        self.conversation = conversation
        self.tool_registry = tool_registry
        self._run_lock = Lock()

    async def run(self, user_input: str) -> AsyncGenerator[OrchestratorEvent, None]:
        try:
            async with self._run_lock:
                model = self.llm_client.model
                if not model:
                    raise ValueError("model is not set")

                start_time = time.perf_counter()
                ttft_ms = None
                with self.conversation.rollback_on_error():
                    self.conversation.add_user_conversation(user_input)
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

                    response.latency_ms = (time.perf_counter() - start_time) * 1000
                    response.ttft_ms = ttft_ms
        except Exception as error:
            yield OrchestratorEvent("error", error=str(error))
            return

        yield OrchestratorEvent("completed", response=response)
