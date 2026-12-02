from stackscout.llm.models.conversation_message import ConversationMessage


class Conversation:
    def __init__(self, system_prompt):
        self._conversations: list[ConversationMessage] = []
        self.system_prompt = system_prompt
        self.add_system_conversation(system_prompt)

    def _add_conversation(self, role, content) -> None:
        message = ConversationMessage(content=content, role=role)
        self._conversations.append(message)

    def add_user_conversation(self, content) -> None:
        self._add_conversation("user", content)

    def add_assistant_conversation(self, content) -> None:
        self._add_conversation("assistant", content)

    def add_system_conversation(self, content) -> None:
        self._add_conversation("system", content)

    def get_conversations(self) -> list[dict]:
        return [
            conversation.model_dump(mode="json")
            for conversation in self._conversations
        ]

    def reset_conversations(self):
        self._conversations = []
        self.add_system_conversation(self.system_prompt)