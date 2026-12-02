from datetime import datetime

from pydantic import AliasPath, BaseModel, Field, field_validator


class PullRequestInfo(BaseModel):
    number: int
    title: str
    description: str | None = Field(default=None, validation_alias="body", max_length=2000)
    state: str
    author: str | None = Field(default=None, validation_alias=AliasPath("user", "login"))
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    merged_at: datetime | None = None
    draft: bool
    html_url: str

    @field_validator("description", mode="before")
    @classmethod
    def truncate_description(cls, value: object) -> object:
        if isinstance(value, str):
            return value[:2000]
        return value
