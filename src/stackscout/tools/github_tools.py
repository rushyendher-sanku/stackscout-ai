from stackscout.clients.github import GitHubClient, GitHubState
from stackscout.config import MAX_TOOL_RESULT_ITEMS
from stackscout.models.internal.external_description import truncate_description
from stackscout.models.internal.issue_info import IssueInfo
from stackscout.models.internal.issue_search_result import IssueSearchResult
from stackscout.models.internal.pull_request_info import PullRequestInfo
from stackscout.models.internal.release_info import ReleaseInfo
from stackscout.models.internal.repository_commit_info import RepositoryCommitInfo
from stackscout.models.internal.repository_info import RepositoryInfo
from stackscout.models.internal.repository_search_result import RepositorySearchResult

DEFAULT_GITHUB_TOOL_ITEMS = min(5, MAX_TOOL_RESULT_ITEMS)


def _limit_description[T: RepositoryInfo | IssueInfo | PullRequestInfo](item: T) -> T:
    return item.model_copy(update={"description": truncate_description(item.description)})


class GitHubTools:
    def __init__(self, client: GitHubClient):
        self.client = client

    async def get_repository(self, owner: str, repo: str) -> RepositoryInfo:
        """Get metadata for a GitHub repository."""
        return _limit_description(await self.client.get_repository(owner, repo))

    async def get_recent_releases(
        self, owner: str, repo: str, limit: int = DEFAULT_GITHUB_TOOL_ITEMS
    ) -> list[ReleaseInfo]:
        """List recent releases for a GitHub repository."""
        limit = min(limit, MAX_TOOL_RESULT_ITEMS)
        releases = await self.client.get_recent_releases(owner, repo)
        return [
            release.model_copy(update={"release_notes": truncate_description(release.release_notes)})
            for release in releases[:limit]
        ]

    async def search_repositories(self, query: str, limit: int = DEFAULT_GITHUB_TOOL_ITEMS) -> RepositorySearchResult:
        """Search GitHub repositories using keywords and search qualifiers."""
        limit = min(limit, MAX_TOOL_RESULT_ITEMS)
        result = await self.client.search_repositories(query)
        return result.model_copy(update={"items": [_limit_description(item) for item in result.items[:limit]]})

    async def get_recent_commits(
        self, owner: str, repo: str, limit: int = DEFAULT_GITHUB_TOOL_ITEMS
    ) -> list[RepositoryCommitInfo]:
        """List recent commits for a GitHub repository."""
        limit = min(limit, MAX_TOOL_RESULT_ITEMS)
        commits = await self.client.get_recent_commits(owner, repo)
        return [
            commit.model_copy(update={"message": truncate_description(commit.message)})
            for commit in commits[:limit]
        ]

    async def search_issues(
        self, owner: str, repo: str, query: str, state: GitHubState = "open", limit: int = DEFAULT_GITHUB_TOOL_ITEMS
    ) -> IssueSearchResult:
        """Search issues in a GitHub repository, optionally including closed issues."""
        limit = min(limit, MAX_TOOL_RESULT_ITEMS)
        result = await self.client.search_issues(owner, repo, query, state=state)
        return result.model_copy(update={"items": [_limit_description(item) for item in result.items[:limit]]})

    async def get_pull_requests(
        self, owner: str, repo: str, state: GitHubState = "open", limit: int = DEFAULT_GITHUB_TOOL_ITEMS
    ) -> list[PullRequestInfo]:
        """List recently updated pull requests, including their merge timestamps when available."""
        limit = min(limit, MAX_TOOL_RESULT_ITEMS)
        pulls = await self.client.get_pull_requests(owner, repo, state=state)
        return [_limit_description(pull) for pull in pulls[:limit]]
