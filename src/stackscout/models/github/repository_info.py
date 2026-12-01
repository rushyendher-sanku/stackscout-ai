from datetime import datetime
from pydantic import BaseModel

from stackscout.models.github.license import License


class RepositoryInfo(BaseModel):
    full_name: str
    description: str
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    pushed_at: datetime | None
    archived: bool
    default_branch: str
    license: License
    html_url: str
