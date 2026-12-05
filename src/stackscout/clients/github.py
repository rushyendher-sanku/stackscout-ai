import time
from typing import Literal, get_args

import httpx
from pydantic import TypeAdapter

from stackscout.clients.base_async_client import BaseAsyncClient
from stackscout.config import GITHUB_TOKEN, GITHUB_TIMEOUT_SECONDS
from stackscout.models.errors import InvalidClientArguments
from stackscout.models.ratelimit.RetryPolicy import RetryPolicy
from stackscout.models.internal.issue_search_result import IssueSearchResult
from stackscout.models.internal.pull_request_info import PullRequestInfo
from stackscout.models.internal.release_info import ReleaseInfo
from stackscout.models.internal.repository_commit_info import RepositoryCommitInfo
from stackscout.models.internal.repository_info import RepositoryInfo
from stackscout.models.internal.repository_search_result import RepositorySearchResult
from stackscout.models.ratelimit import RateLimitError


GitHubState = Literal["open", "closed", "all"]
MAX_RESULT_LIMIT = 100


class GitHubClient(BaseAsyncClient):
    provider = "GitHub"
    _RELEASE_LIST_ADAPTER = TypeAdapter(list[ReleaseInfo])
    _COMMIT_LIST_ADAPTER = TypeAdapter(list[RepositoryCommitInfo])
    _PULL_REQUEST_LIST_ADAPTER = TypeAdapter(list[PullRequestInfo])

    def __init__(
        self, timeout: float = GITHUB_TIMEOUT_SECONDS, *, retry_policy: RetryPolicy | None = None
    ):
        headers = {}
        if GITHUB_TOKEN:
            headers["Authorization"] = f"token {GITHUB_TOKEN}"

        super().__init__(
            endpoint="https://api.github.com",
            timeout=timeout,
            headers=headers,
            retry_policy=retry_policy if retry_policy is not None else RetryPolicy(),
        )

    def _rate_limit_error(self, response: httpx.Response) -> RateLimitError | None:
        if response.status_code not in {403, 429}:
            return None

        retry_after = self._retry_after(response)
        quota_exhausted = response.headers.get("X-RateLimit-Remaining") == "0"
        secondary_limit = "secondary rate limit" in response.text.lower()
        if response.status_code == 403 and not (
            quota_exhausted or secondary_limit or retry_after is not None
        ):
            return None

        if quota_exhausted:
            reset = response.headers.get("X-RateLimit-Reset")
            try:
                if reset is not None:
                    retry_after = max(retry_after or 0.0, int(reset) - time.time())
            except (ValueError, OverflowError):
                pass
            resource = response.headers.get("X-RateLimit-Resource")
            category = f" for {resource}" if resource else ""
            message = f"GitHub is temporarily unavailable because its API quota{category} is exhausted."
        else:
            if retry_after is None and secondary_limit:
                retry_after = 60.0
            message = "GitHub is temporarily unavailable due to rate limiting."

        return RateLimitError(self.provider, retry_after, message)

    async def get_repository(self, owner: str, repo: str) -> RepositoryInfo:
        self._validate_repository(owner, repo)
        github_response = await self._get(f"/repos/{owner}/{repo}")
        return RepositoryInfo.model_validate(github_response)

    async def get_recent_releases(self, owner: str, repo: str, limit: int = 5) -> list[ReleaseInfo]:
        self._validate_repository(owner, repo)
        self._validate_limit(limit)
        params = {"per_page": limit}
        github_release_info = await self._get(f"/repos/{owner}/{repo}/releases", params=params)
        return self._RELEASE_LIST_ADAPTER.validate_python(github_release_info)

    async def search_repositories(self, query: str, limit: int = 5) -> RepositorySearchResult:
        self._validate_limit(limit)
        query = self._validate_query(query)

        params = {"q": query, "per_page": limit}
        github_search = await self._get("/search/repositories", params=params)
        return RepositorySearchResult.model_validate(github_search)

    async def get_recent_commits(self, owner:str, repo: str, limit: int = 5) -> list[RepositoryCommitInfo] :
        self._validate_repository(owner, repo)
        self._validate_limit(limit)
        params = {"per_page": limit}

        github_commits = await self._get(f"/repos/{owner}/{repo}/commits", params=params)
        return self._COMMIT_LIST_ADAPTER.validate_python(github_commits)

    async def search_issues(
        self, owner: str, repo: str, query: str, state: GitHubState = "open", limit: int = 5
    ) -> IssueSearchResult:
        self._validate_repository(owner, repo)
        self._validate_limit(limit)
        self._validate_state(state)
        query = self._validate_query(query)

        search_query = f"repo:{owner}/{repo} is:issue {query}"
        if state != "all":
            search_query += f" is:{state}"

        params = {"q": search_query, "per_page": limit}
        github_search_issue_info = await self._get(f"/search/issues", params=params)
        return IssueSearchResult.model_validate(github_search_issue_info)

    async def get_pull_requests(
        self, owner: str, repo: str, state: GitHubState = "open", limit: int = 5
    ) -> list[PullRequestInfo]:
        self._validate_repository(owner, repo)
        self._validate_limit(limit)
        self._validate_state(state)

        params = {"state": state, "per_page": limit, "sort": "updated", "direction": "desc"}
        github_pr_response = await self._get(f"/repos/{owner}/{repo}/pulls", params=params)
        return self._PULL_REQUEST_LIST_ADAPTER.validate_python(github_pr_response)

    @staticmethod
    def _validate_repository(owner: str, repo: str) -> None:
        for name, value in (("owner", owner), ("repo", repo)):
            if not isinstance(value, str) or not value.strip() or "/" in value:
                raise InvalidClientArguments(f"{name} must be a nonblank string without '/'")

    @staticmethod
    def _validate_limit(limit: int) -> None:
        if not isinstance(limit, int) or isinstance(limit, bool):
            raise InvalidClientArguments("Limit must be an integer")
        if not 1 <= limit <= MAX_RESULT_LIMIT:
            raise InvalidClientArguments(f"Limit must be between 1 and {MAX_RESULT_LIMIT}")

    @staticmethod
    def _validate_query(query: str) -> str:
        if not isinstance(query, str) or not (trimmed_query := query.strip()):
            raise InvalidClientArguments("Query must be a nonblank string")
        return trimmed_query

    @staticmethod
    def _validate_state(state: GitHubState) -> None:
        valid_states = get_args(GitHubState)
        if state not in valid_states:
            raise InvalidClientArguments(f"State must be one of: {', '.join(valid_states)}")
