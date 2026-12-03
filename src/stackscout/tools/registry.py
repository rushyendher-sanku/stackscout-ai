from stackscout.tools.models.tool_definition import ToolDefinition


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if not tool.name or not tool.description:
            raise ValueError(f"Tool name and description are required")
        if tool.name in self._tools:
            raise ValueError(f"Tool {tool.name} already registered")
        self._tools[tool.name.strip().lower()] = tool

    def get(self, name: str) -> ToolDefinition:
        if name not in self._tools:
            raise ValueError(f"Tool {name} not registered")
        return self._tools[name.strip().lower()]

    def get_tool_definitions(self) -> list[dict]:
        return [self._build_tool_definition(tool) for tool in self._tools.values()]

    @staticmethod
    def _build_tool_definition(tool: ToolDefinition) -> dict:
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.args_model.model_json_schema()
            }
        }
