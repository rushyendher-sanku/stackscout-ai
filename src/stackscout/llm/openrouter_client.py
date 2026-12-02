import json
from collections.abc import AsyncIterator
from typing import Any

from stackscout.clients.base_async_client import BaseAsyncClient
from stackscout.config import OPENROUTER_API_KEY

import httpx

from stackscout.llm.models.llm_stream_event import LLMStreamEvent
from stackscout.llm.models.token_usage import TokenUsage

ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

class OpenRouterClient(BaseAsyncClient):

    def __init__(self, model: str | None, timeout: float = 10.0):
        headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
        super().__init__(
            endpoint = ENDPOINT,
            timeout=timeout,
            headers=headers
        )

        self.model = model

    async def stream(self, messages: list[dict], schema: dict | None, tools: list[dict] | None) -> AsyncIterator[LLMStreamEvent]:
        if not self.model:
            raise ValueError("model is not set")
        if not OPENROUTER_API_KEY:
            raise ValueError("OpenRouter API key is not set")

        payload = self.build_payload(messages, schema, tools, stream=True)
        finish_emitted = False
        try:
            async with self.client.stream(method="post", url=ENDPOINT, json=payload) as response:
                response.raise_for_status()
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
                    content = (choice.get("delta") or {}).get("content")
                    finish_reason = choice.get("finish_reason")
                    if finish_reason == "error":
                        raise RuntimeError("LLM stream ended with an error finish reason")

                    if isinstance(content, str) and content:
                        yield self.build_stream_event("text_delta", content=content)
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
    ) -> LLMStreamEvent:
        return LLMStreamEvent(
            event_type=event_type,
            content=content,
            finish_reason=finish_reason,
            usage=usage,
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
                      schema: dict | None,
                      tools: list[dict] | None, stream: bool):
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream
        }
        if tools:
            payload.update({"tools": tools, "tool_choice": "auto"})
        if stream:
            payload["stream_options"] = {"include_usage": True}

        return payload
