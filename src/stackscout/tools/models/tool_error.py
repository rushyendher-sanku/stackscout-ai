from pydantic import BaseModel


class ToolError(BaseModel):
    error_code: str
    message: str
