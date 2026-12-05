from pydantic import BaseModel, Field, ConfigDict

from stackscout.clients.github import GitHubState
from stackscout.config import MAX_TOOL_RESULT_ITEMS
from stackscout.tools.github_tools import DEFAULT_GITHUB_TOOL_ITEMS


class RepositoryArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    owner: str = Field(description="Owner of the repository")
    repo: str = Field(description="Name of the repository")

class RepositoryListArgs(RepositoryArgs):
    limit: int = Field(
        default=DEFAULT_GITHUB_TOOL_ITEMS,
        ge=1,
        le=MAX_TOOL_RESULT_ITEMS,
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
        default=DEFAULT_GITHUB_TOOL_ITEMS,
        ge=1,
        le=MAX_TOOL_RESULT_ITEMS,
        description="Maximum number of repositories to return",
    )
