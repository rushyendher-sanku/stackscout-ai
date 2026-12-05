import json
from collections.abc import AsyncGenerator
from typing import Any

from stackscout.clients.base_async_client import BaseAsyncClient
from stackscout.config import MAX_LLM_OUTPUT_TOKENS, OPENROUTER_API_KEY, OPENROUTER_TIMEOUT_SECONDS

import httpx

from stackscout.llm.models.llm_stream_event import LLMStreamEvent
from stackscout.llm.models.token_usage import TokenUsage
from stackscout.tools.models.tool_call_delta import ToolCallDelta

ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

class OpenRouterClient(BaseAsyncClient):
    provider = "OpenRouter"

    def __init__(self, model: str | None, timeout: float = OPENROUTER_TIMEOUT_SECONDS):
        headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
        limits = httpx.Limits(max_connections=5, max_keepalive_connections=2, keepalive_expiry=30)
        super().__init__(
            endpoint = ENDPOINT,
            timeout=timeout,
            headers=headers,
            limits=limits
        )

        self.model = model

    async def stream(self, messages: list[dict], tools: list[dict] | None) -> AsyncGenerator[LLMStreamEvent, None]:
        if not self.model:
            raise ValueError("model is not set")
        if not OPENROUTER_API_KEY:
            raise ValueError("OpenRouter API key is not set")

        payload = self.build_payload(messages, tools, stream=True)
        finish_emitted = False
        try:
            async with self.client.stream(method="post", url=ENDPOINT, json=payload) as response:
                self._raise_for_status(response)
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[len("data:") :].strip()
                    if data == "[DONE]":
                        yield self.build_stream_event("completed")
                        return

                    chunk = json.loads(data)
                    if chunk.get("error"):
                        raise RuntimeError(f"LLM stream error: {chunk['error']}")

                    usage = chunk.get("usage")
                    if usage:
                        yield self.build_stream_event(
                            "usage",
                            usage=self.build_token_usage(usage),
                        )
                    choices = chunk.get("choices")
                    if not choices:
                        continue

                    choice = choices[0]
                    delta = choice.get("delta") or {}
                    content = delta.get("content")
                    finish_reason = choice.get("finish_reason")
                    if finish_reason == "error":
                        raise RuntimeError("LLM stream ended with an error finish reason")

                    if isinstance(content, str) and content:
                        yield self.build_stream_event("text_delta", content=content)
                    for tool_call in delta.get("tool_calls") or []:
                        function = tool_call.get("function") or {}
                        yield self.build_stream_event(
                            "tool_call_delta",
                            tool_call_delta=ToolCallDelta(
                                index=tool_call["index"],
                                tool_call_id=tool_call.get("id"),
                                name=function.get("name"),
                                arguments_delta=function.get("arguments"),
                            ),
                        )
                    if finish_reason is not None and not finish_emitted:
                        finish_emitted = True
                        yield self.build_stream_event(
                            "finish",
                            finish_reason=finish_reason,
                        )

                raise RuntimeError("LLM stream interrupted before [DONE]")
        except httpx.TimeoutException as error:
            raise RuntimeError("LLM request timed out") from error
        except httpx.HTTPStatusError as error:
            raise RuntimeError(f"LLM API returned HTTP {error.response.status_code}") from error
        except httpx.RequestError as error:
            raise RuntimeError(f"LLM network/request error: {error}") from error

    @staticmethod
    def build_stream_event(
        event_type: str,
        *,
        content: str | None = None,
        finish_reason: str | None = None,
        usage: TokenUsage | None = None,
        tool_call_delta: ToolCallDelta | None = None,
    ) -> LLMStreamEvent:
        return LLMStreamEvent(
            event_type=event_type,
            content=content,
            finish_reason=finish_reason,
            usage=usage,
            tool_call_delta=tool_call_delta,
        )

    @staticmethod
    def build_token_usage(token_usage: dict[str, Any]) -> TokenUsage:
        token_usage = TokenUsage(
            input_tokens=token_usage.get("prompt_tokens", 0),
            output_tokens=token_usage.get("completion_tokens", 0),
            total_tokens=token_usage.get("total_tokens", 0)
        )
        return token_usage

    def build_payload(self,
                      messages: list[dict],
                      tools: list[dict] | None, stream: bool):
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "max_completion_tokens": MAX_LLM_OUTPUT_TOKENS,
        }
        if tools:
            payload.update({"tools": tools, "tool_choice": "auto"})
        if stream:
            payload["stream_options"] = {"include_usage": True}

        return payload
