from datetime import datetime

from pydantic import BaseModel, Field

from stackscout.models.github.issue_info import Reaction


class IssueInfo(BaseModel):
    number: int
    title: str
    description: str | None = Field(validation_alias="body")
    state: str
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    comments_count: int = Field(validation_alias="comments")
    html_url: str
    reactions: Reaction
