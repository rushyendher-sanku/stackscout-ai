from datetime import datetime

from pydantic import AliasPath, BaseModel, Field


class PullRequestInfo(BaseModel):
    number: int
    title: str
    description: str | None = Field(default=None, validation_alias="body")
    state: str
    author: str | None = Field(default=None, validation_alias=AliasPath("user", "login"))
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    merged_at: datetime | None = None
    draft: bool
    html_url: str
