from datetime import datetime
from pydantic import BaseModel, Field

class Reaction(BaseModel):
    total_count: int
    plus: int = Field(validation_alias="+1")
    minus: int = Field(validation_alias="-1")
    heart: int

class IssueInfo(BaseModel):
    number: int
    title: str
    body: str | None
    state: str
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    comments: int
    html_url: str
    reactions: Reaction