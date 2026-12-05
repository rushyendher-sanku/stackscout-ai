from typing import Self

from pydantic import BaseModel, Field

from stackscout.models.ratelimit import RateLimitError


class ToolError(BaseModel):
    error_code: str
    message: str
    provider: str | None = Field(default=None, exclude_if=lambda value: value is None)
    retry_after_seconds: float | None = Field(default=None, exclude_if=lambda value: value is None)

    @classmethod
    def from_rate_limit(cls, error: RateLimitError) -> Self:
        return cls(
            error_code="RATE_LIMITED",
            message=error.message,
            provider=error.provider,
            retry_after_seconds=error.retry_after_seconds,
        )
