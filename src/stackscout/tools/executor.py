import httpx
from pydantic import ValidationError

from stackscout.clients.errors import InvalidClientArguments
from stackscout.tools.models.tool_call import ToolCall
from stackscout.tools.models.tool_error import ToolError
from stackscout.tools.models.tool_result import ToolResult
from stackscout.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    async def execute(self, tool_call: ToolCall) -> ToolResult:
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
        except httpx.TimeoutException:
            return self._failure(name, tool_call_id, "TIMEOUT", "The API request timed out.")
        except httpx.HTTPStatusError as exc:
            return self._failure(name, tool_call_id, "HTTP_ERROR", f"The API returned HTTP {exc.response.status_code}.")
        except httpx.TransportError:
            return self._failure(name, tool_call_id, "NETWORK_ERROR", "A network error occurred during the API request.")
        except Exception:
            return self._failure(name, tool_call_id, "EXECUTION_ERROR", "An unexpected error occurred during tool execution.")

        return ToolResult(tool_name=name, tool_call_id=tool_call_id, success=True, data=tool_output, error=None)

    @staticmethod
    def _failure(name: str, tool_call_id: str, code: str, message: str) -> ToolResult:
        return ToolResult(
            tool_name=name, tool_call_id=tool_call_id, success=False, data=None,
            error=ToolError(error_code=code, message=message),
        )
