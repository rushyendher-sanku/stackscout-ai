import asyncio

from stackscout.cli.chat import ChatCLI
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
        await ChatCLI(orchestrator).run()


def main() -> None:
    try:
        asyncio.run(run_cli())
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
