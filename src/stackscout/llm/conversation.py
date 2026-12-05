import json
from collections.abc import Iterator
from contextlib import contextmanager

from stackscout.llm.models.conversation_message import ConversationMessage
from stackscout.tools.models.tool_call import ToolCall


def _serialize_tool_call(tool_call: ToolCall) -> dict:
    return {
        "id": tool_call.tool_call_id,
        "type": "function",
        "function": {
            "name": tool_call.tool_name,
            "arguments": json.dumps(tool_call.arguments or {}, separators=(",", ":")),
        },
    }


class Conversation:
    def __init__(self, system_prompt):
        self._conversations: list[ConversationMessage] = []
        self.system_prompt = system_prompt
        self.add_system_conversation(system_prompt)

    def _add_conversation(self, role, content, tool_call_id = None, tool_calls = None) -> None:
        message = ConversationMessage(content=content, role=role, tool_call_id=tool_call_id, tool_calls=tool_calls)
        self._conversations.append(message)

    def add_user_conversation(self, content) -> None:
        self._add_conversation("user", content)

    def add_assistant_conversation(self, content) -> None:
        self._add_conversation("assistant", content)

    def add_system_conversation(self, content) -> None:
        self._add_conversation("system", content)

    def add_assistant_tool_call_conversation(
        self, tool_calls: list[ToolCall], content: str | None = None
    ) -> None:
        self._add_conversation(
            role="assistant",
            content=content,
            tool_calls=[_serialize_tool_call(tool_call) for tool_call in tool_calls],
        )

    def add_tool_message(self, tool_message: str, tool_call_id: str):
        self._add_conversation("tool", tool_message, tool_call_id)

    @contextmanager
    def rollback_on_error(self) -> Iterator[None]:
        message_count = len(self._conversations)
        try:
            yield
        except BaseException:
            del self._conversations[message_count:]
            raise

    def get_conversations(self) -> list[dict]:
        return [
            conversation.model_dump(mode="json", exclude_defaults=True)
            for conversation in self._conversations
        ]

    def user_turn_count(self) -> int:
        return sum(message.role == "user" for message in self._conversations)

    def reset_conversations(self):
        self._conversations = []
        self.add_system_conversation(self.system_prompt)
