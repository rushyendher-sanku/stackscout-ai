from datetime import datetime
from pydantic import BaseModel, Field, field_validator

from stackscout.models.github.issue_info import Reaction


class IssueInfo(BaseModel):
    number: int
    title: str
    description: str | None = Field(validation_alias="body", max_length=2000)
    state: str
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    comments_count: int = Field(validation_alias="comments")
    html_url: str
    reactions: Reaction

    @field_validator("description", mode="before")
    @classmethod
    def truncate_description(cls, value: object) -> object:
        if isinstance(value, str):
            return value[:2000]
        return value