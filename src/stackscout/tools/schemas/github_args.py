from pydantic import BaseModel, Field, ConfigDict

from stackscout.clients.github import MAX_RESULT_LIMIT, GitHubState


class RepositoryArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    owner: str = Field(description="Owner of the repository")
    repo: str = Field(description="Name of the repository")

class RepositoryListArgs(RepositoryArgs):
    limit: int = Field(
        default=5,
        ge=1,
        le=MAX_RESULT_LIMIT,
        description="Maximum number of results to return"
    )

class RepositoryStateArgs(RepositoryListArgs):
    state: GitHubState = Field(
        default="open",
        description="Filter by open, closed or all states"
    )

class IssueSearchArgs(RepositoryStateArgs):
    query: str = Field(
        min_length=1,
        description="Keywords to search for within repository issues"
    )

class RepositorySearchArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(description="Search query")
    limit: int = Field(
        default=5,
        ge=1,
        le=MAX_RESULT_LIMIT,
        description="Maximum number of repositories to return",
    )
