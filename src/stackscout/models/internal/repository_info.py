from datetime import datetime
from pydantic import BaseModel, Field, AliasPath

class RepositoryInfo(BaseModel):
    repo: str = Field(validation_alias="name")
    full_name: str
    owner: str = Field(validation_alias=AliasPath("owner", "login"))
    description: str | None = None
    stars: int = Field(validation_alias="stargazers_count", ge=0)
    forks: int = Field(validation_alias="forks_count", ge=0)
    open_issues: int = Field(validation_alias="open_issues_count", ge=0)
    last_pushed_at: datetime | None = Field(default=None, validation_alias="pushed_at")
    archived: bool
    default_branch: str
    license: str | None = Field(default=None, validation_alias=AliasPath("license", "spdx_id"))
    html_url: str
