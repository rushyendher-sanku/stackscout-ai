from stackscout.clients.github import GitHubClient, GitHubState
from stackscout.models.internal.issue_search_result import IssueSearchResult
from stackscout.models.internal.pull_request_info import PullRequestInfo
from stackscout.models.internal.release_info import ReleaseInfo
from stackscout.models.internal.repository_commit_info import RepositoryCommitInfo
from stackscout.models.internal.repository_info import RepositoryInfo
from stackscout.models.internal.repository_search_result import RepositorySearchResult


class GitHubTools:
    def __init__(self, client: GitHubClient):
        self.client = client

    async def get_repository(self, owner: str, repo: str) -> RepositoryInfo:
        """Get metadata for a GitHub repository."""
        return await self.client.get_repository(owner, repo)

    async def get_recent_releases(
        self, owner: str, repo: str, limit: int = 5
    ) -> list[ReleaseInfo]:
        """List recent releases for a GitHub repository."""
        return await self.client.get_recent_releases(owner, repo, limit=limit)

    async def search_repositories(self, query: str, limit: int = 5) -> RepositorySearchResult:
        """Search GitHub repositories using keywords and search qualifiers."""
        return await self.client.search_repositories(query, limit=limit)

    async def get_recent_commits(
        self, owner: str, repo: str, limit: int = 5
    ) -> list[RepositoryCommitInfo]:
        """List recent commits for a GitHub repository."""
        return await self.client.get_recent_commits(owner, repo, limit=limit)

    async def search_issues(
        self, owner: str, repo: str, query: str, state: GitHubState = "open", limit: int = 5
    ) -> IssueSearchResult:
        """Search issues in a GitHub repository, optionally including closed issues."""
        return await self.client.search_issues(owner, repo, query, state=state, limit=limit)

    async def get_pull_requests(
        self, owner: str, repo: str, state: GitHubState = "open", limit: int = 5
    ) -> list[PullRequestInfo]:
        """List recently updated pull requests, including their merge timestamps when available."""
        return await self.client.get_pull_requests(owner, repo, state=state, limit=limit)
