import asyncio
import sys
from contextlib import aclosing

from stackscout.clients.github import GitHubClient
from stackscout.clients.pypi import PyPIClient
from stackscout.config import OPENROUTER_LLM_MODEL
from stackscout.llm.conversation import Conversation
from stackscout.llm.openrouter_client import OpenRouterClient
from stackscout.llm.orchestrator import Orchestrator
from stackscout.tools.dispatcher import ToolDispatcher
from stackscout.tools.executor import ToolExecutor
from stackscout.tools.github_tools import GitHubTools
from stackscout.tools.pypi_tools import PyPITools
from stackscout.tools.registry_builder import build_tool_registry


async def run_cli() -> None:
    if not OPENROUTER_LLM_MODEL:
        raise SystemExit("OPENROUTER_LLM_MODEL is not set")

    conversation = Conversation("You are a helpful assistant.")
    async with (
        OpenRouterClient(model=OPENROUTER_LLM_MODEL) as client,
        GitHubClient() as github_client,
        PyPIClient() as pypi_client,
    ):
        registry = build_tool_registry(GitHubTools(github_client), PyPITools(pypi_client))
        dispatcher = ToolDispatcher(ToolExecutor(registry))
        orchestrator = Orchestrator(client, dispatcher, conversation, registry)
        while True:
            print("You: ", end="", flush=True)
            try:
                user_input = input().strip()
            except EOFError:
                print()
                break
            if not user_input:
                continue

            print("Assistant: ", end="", flush=True)
            async with aclosing(orchestrator.run(user_input)) as turn:
                async for event in turn:
                    if event.event_type == "text_delta":
                        print(event.text_delta, end="", flush=True)
                    elif event.event_type == "completed" and event.response is not None:
                        usage = event.response.usage
                        metrics = (
                            f"Metrics | Lat {event.response.latency_ms:.0f} ms"
                            f" | In {usage.input_tokens if usage else 'n/a'}"
                            f" | Out {usage.output_tokens if usage else 'n/a'}"
                            f" | Tot {usage.total_tokens if usage else 'n/a'} tok"
                        )
                        if sys.stdout.isatty():
                            metrics = f"\033[36m{metrics}\033[0m"
                        print(f"\n{metrics}", flush=True)
                    elif event.event_type == "error":
                        print()
                        print(f"Error: {event.error}", file=sys.stderr)


def main() -> None:
    try:
        asyncio.run(run_cli())
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
