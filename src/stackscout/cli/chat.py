from contextlib import aclosing
from math import ceil

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.spinner import Spinner
from rich.text import Text

from stackscout.llm.models.llm_response import LLMResponse
from stackscout.llm.orchestrator import Orchestrator
from stackscout.tools.models.tool_error import ToolError


class ChatCLI:
    def __init__(self, orchestrator: Orchestrator):
        self.orchestrator = orchestrator
        self.console = Console()
        self.error_console = Console(stderr=True)

    async def run(self) -> None:
        while True:
            try:
                user_input = self.console.input("[bold cyan]You[/bold cyan] › ")
            except EOFError:
                self.console.print()
                return
            if user_input.strip() == "/reset":
                await self.orchestrator.reset_conversation()
                self.console.print("Conversation reset.")
            elif user_input.strip():
                await self._show_turn(user_input)

    async def _show_turn(self, user_input: str) -> None:
        self.console.print("[bold green]Assistant[/bold green]")
        interactive = self.console.is_terminal
        fragments: list[str] = []
        response = None
        error = None
        notice = None
        timed_out = False
        rate_limits: dict[str, ToolError] = {}

        with Live(
            Spinner("dots", text="Waiting for assistant…"),
            console=self.console,
            transient=False,
            auto_refresh=interactive,
        ) as live:
            async with aclosing(self.orchestrator.run(user_input)) as turn:
                async for event in turn:
                    if event.event_type == "text_delta" and event.text_delta:
                        fragments.append(event.text_delta)
                        if interactive:
                            live.update(Markdown("".join(fragments)))
                        else:
                            self.console.print(Text(event.text_delta), end="", soft_wrap=True)
                    elif event.event_type == "completed":
                        response = event.response
                        notice = event.notice
                    elif event.event_type == "error":
                        error = event.error
                    elif event.event_type == "timed_out":
                        timed_out = True
                    elif event.rate_limit is not None:
                        rate_limits[event.rate_limit.message] = event.rate_limit

            if not interactive or not fragments:
                live.transient = True

        if not interactive and fragments:
            self.console.print()

        for rate_limit in rate_limits.values():
            message = rate_limit.message
            if rate_limit.retry_after_seconds is not None and rate_limit.retry_after_seconds > 0:
                seconds = ceil(rate_limit.retry_after_seconds)
                unit = "second" if seconds == 1 else "seconds"
                message += f" Try again in {seconds} {unit}."
            self.error_console.print(Text(message, style="bold yellow"))

        if timed_out:
            self.error_console.print(
                Text("[Interaction timed out. The response is incomplete.]", style="bold yellow")
            )
        elif response is not None:
            self._show_metrics(response)
        elif error is not None:
            self.error_console.print(Text(f"Error: {error}", style="bold red"))
        if notice is not None:
            self.console.print(Text(notice, style="bold yellow"))

    def _show_metrics(self, response: LLMResponse) -> None:
        usage = response.usage
        self.console.print(
            f"Metrics | Lat {response.latency_ms:.0f} ms"
            f" | In {usage.input_tokens if usage else 'n/a'}"
            f" | Out {usage.output_tokens if usage else 'n/a'}"
            f" | Tot {usage.total_tokens if usage else 'n/a'} tok",
            style="cyan",
            highlight=False,
            soft_wrap=True,
        )
