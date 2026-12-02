from typing import Literal, get_args

from pydantic import TypeAdapter

from stackscout.config import GITHUB_TOKEN, GITHUB_TIMEOUT_SECONDS
from stackscout.models.internal.issue_search_result import IssueSearchResult
from stackscout.models.internal.pull_request_info import PullRequestInfo
from stackscout.models.internal.release_info import ReleaseInfo
from stackscout.models.internal.repository_commit_info import RepositoryCommitInfo
from stackscout.models.internal.repository_info import RepositoryInfo

import httpx

from stackscout.models.internal.repository_search_result import RepositorySearchResult


GitHubState = Literal["open", "closed", "all"]
MAX_RESULT_LIMIT = 20


class GitHubClient:
    _RELEASE_LIST_ADAPTER = TypeAdapter(list[ReleaseInfo])
    _COMMIT_LIST_ADAPTER = TypeAdapter(list[RepositoryCommitInfo])
    _PULL_REQUEST_LIST_ADAPTER = TypeAdapter(list[PullRequestInfo])

    def __init__(self, timeout: int = GITHUB_TIMEOUT_SECONDS):
        self.endpoint = "https://api.github.com"
        self.timeout = timeout
        self.headers = {}
        if GITHUB_TOKEN:
            self.headers.update(
                {"Authorization": f"token {GITHUB_TOKEN}"}
            )

        # Client initialization
        self.client = httpx.AsyncClient(
            base_url=self.endpoint,
            timeout=self.timeout,
            headers=self.headers
        )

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

    async def _get(self, path: str, params: dict | None = None):
        if not path:
            raise ValueError("Path not provided")

        response = await self.client.get(url=path, params=params)
        response.raise_for_status()
        return response.json()

    def _validate_repository(self, owner: str, repo: str) -> None:
        for name, value in (("owner", owner), ("repo", repo)):
            if not isinstance(value, str) or not value.strip() or "/" in value:
                raise ValueError(f"{name} must be a nonblank string without '/'")

    def _validate_limit(self, limit: int) -> None:
        if not isinstance(limit, int) or isinstance(limit, bool):
            raise ValueError("Limit must be an integer")
        if not 1 <= limit <= MAX_RESULT_LIMIT:
            raise ValueError(f"Limit must be between 1 and {MAX_RESULT_LIMIT}")

    def _validate_query(self, query: str) -> str:
        if not isinstance(query, str) or not (trimmed_query := query.strip()):
            raise ValueError("Query must be a nonblank string")
        return trimmed_query

    def _validate_state(self, state: GitHubState) -> None:
        valid_states = get_args(GitHubState)
        if state not in valid_states:
            raise ValueError(f"State must be one of: {', '.join(valid_states)}")

    async def __aenter__(self):
        await self.client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.client.__aexit__(exc_type, exc_value, traceback)
