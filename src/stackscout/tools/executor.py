import httpx
from pydantic import ValidationError

from stackscout.config import MAX_TOOL_RESULT_BYTES
from stackscout.models.errors import InvalidClientArguments
from stackscout.models.ratelimit import RateLimitError
from stackscout.tools.models.tool_call import ToolCall
from stackscout.tools.models.tool_error import ToolError
from stackscout.tools.models.tool_result import ToolResult
from stackscout.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    async def execute(self, tool_call: ToolCall) -> ToolResult:
        name, call_id = tool_call.tool_name, tool_call.tool_call_id
        try:
            result = await self._execute(tool_call)
            if len(result.model_dump_json().encode("utf-8")) <= MAX_TOOL_RESULT_BYTES:
                return result
        except Exception:
            result = self._failure(name, call_id, "EXECUTION_ERROR", "An unexpected error occurred during tool execution.")
        else:
            result = self._failure(name, call_id, "RESULT_TOO_LARGE", "The tool result exceeded the configured size limit.")

        if len(result.model_dump_json().encode("utf-8")) > MAX_TOOL_RESULT_BYTES:
            raise ValueError("The tool result size limit cannot accommodate the tool error response.")
        return result

    async def _execute(self, tool_call: ToolCall) -> ToolResult:
        name = tool_call.tool_name
        tool_call_id = tool_call.tool_call_id
        arguments = tool_call.arguments
        try:
            tool_definition = self.registry.get(name)
        except ValueError as exc:
            return self._failure(name, tool_call_id, "TOOL_NOT_FOUND", str(exc))

        try:
            valid_arguments = tool_definition.args_model.model_validate(arguments, strict=True)
        except ValidationError as exc:
            details = "; ".join(
                f"{'.'.join(map(str, error['loc'])) or 'arguments'}: {error['msg']}"
                for error in exc.errors(include_input=False)
            )
            return self._failure(name, tool_call_id, "INVALID_ARGUMENTS", details)

        try:
            tool_output = await tool_definition.handler(**valid_arguments.model_dump())
        except InvalidClientArguments as exc:
            return self._failure(name, tool_call_id, "INVALID_ARGUMENTS", str(exc))
        except RateLimitError as exc:
            return ToolResult(
                tool_name=name, tool_call_id=tool_call_id, success=False,
                error=ToolError.from_rate_limit(exc),
            )
        except httpx.TimeoutException:
            return self._failure(name, tool_call_id, "TIMEOUT", "The API request timed out.")
        except httpx.HTTPStatusError as exc:
            return self._failure(name, tool_call_id, "HTTP_ERROR", f"The API returned HTTP {exc.response.status_code}.")
        except httpx.TransportError:
            return self._failure(name, tool_call_id, "NETWORK_ERROR", "A network error occurred during the API request.")
        return ToolResult(tool_name=name, tool_call_id=tool_call_id, success=True, data=tool_output, error=None)

    @staticmethod
    def _failure(name: str, tool_call_id: str, code: str, message: str) -> ToolResult:
        return ToolResult(
            tool_name=name, tool_call_id=tool_call_id, success=False, data=None,
            error=ToolError(error_code=code, message=message),
        )
