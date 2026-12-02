import asyncio

from stackscout.tools.executor import ToolExecutor
from stackscout.tools.models.tool_call import ToolCall
from stackscout.tools.models.tool_error import ToolError
from stackscout.tools.models.tool_result import ToolResult


class ToolDispatcher:
    def __init__(self, executor: ToolExecutor, max_concurrency: int = 3):
        if not isinstance(max_concurrency, int) or max_concurrency < 1:
            raise ValueError("max_concurrency must be a positive integer")
        self.executor = executor
        self.max_concurrency = max_concurrency
        self._semaphore = asyncio.Semaphore(max_concurrency)

    async def dispatch(self, tool_calls: list[ToolCall]) -> list[ToolResult]:
        tasks = [asyncio.create_task(self._execute(tool_call)) for tool_call in tool_calls]
        try:
            results = await asyncio.gather(*tasks)
            return list(results)
        except asyncio.CancelledError:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise

    async def _execute(self, tool_call: ToolCall) -> ToolResult:
        async with self._semaphore:
            try:
                return await self.executor.execute(tool_call)
            except Exception:
                return ToolResult(
                    tool_name=tool_call.tool_name,
                    tool_call_id=tool_call.tool_call_id,
                    success=False,
                    error=ToolError(
                        error_code="EXECUTION_ERROR",
                        message="An unexpected error occurred during tool execution.",
                    ),
                )
