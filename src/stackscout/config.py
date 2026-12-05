import os

from dotenv import load_dotenv

load_dotenv()


def _positive_int(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


MAX_USER_INPUT_CHARS = _positive_int("MAX_USER_INPUT_CHARS", 4000)
MAX_LLM_OUTPUT_TOKENS = _positive_int("MAX_LLM_OUTPUT_TOKENS", 4096)
MAX_TOOL_RESULT_ITEMS = _positive_int("MAX_TOOL_RESULT_ITEMS", 20)
MAX_TOOL_RESULT_BYTES = _positive_int("MAX_TOOL_RESULT_BYTES", 65536)
MAX_EXTERNAL_DESCRIPTION_CHARS = _positive_int("MAX_EXTERNAL_DESCRIPTION_CHARS", 2000)
MAX_CONVERSATION_TURNS = _positive_int("MAX_CONVERSATION_TURNS", 20)

INTERACTION_TIMEOUT_SECONDS = int(os.getenv("INTERACTION_TIMEOUT_SECONDS", "120"))
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_TIMEOUT_SECONDS = int(os.getenv("GITHUB_TIMEOUT_SECONDS", 10))
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_LLM_MODEL = os.getenv("OPENROUTER_LLM_MODEL")
OPENROUTER_TIMEOUT_SECONDS = _positive_int("OPENROUTER_TIMEOUT_SECONDS", 60)
