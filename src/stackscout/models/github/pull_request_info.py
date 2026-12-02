from datetime import datetime

from pydantic import BaseModel


class PullRequestUser(BaseModel):
    login: str


class PullRequestInfo(BaseModel):
    number: int
    title: str
    body: str | None = None
    state: str
    user: PullRequestUser | None = None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    merged_at: datetime | None = None
    draft: bool
    html_url: str

