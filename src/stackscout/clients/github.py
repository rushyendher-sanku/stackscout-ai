from pydantic import TypeAdapter

from stackscout.config import GITHUB_TOKEN, GITHUB_TIMEOUT_SECONDS
from stackscout.models.internal.release_info import ReleaseInfo
from stackscout.models.internal.repository_info import RepositoryInfo

import httpx

class GithubClient:
    _RELEASE_LIST_ADAPTER = TypeAdapter(list[ReleaseInfo])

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
        if not 1 <= limit <= 20:
            raise ValueError("Limit must be between 1 and 20")
        params = {"per_page": limit}
        github_release_info = await self._get(f"/repos/{owner}/{repo}/releases", params=params)
        return self._RELEASE_LIST_ADAPTER.validate_python(github_release_info)

    async def _get(self, path: str, params: dict | None = None):
        if not path:
            raise ValueError("Path not provided")

        response = await self.client.get(url=path, params=params)
        response.raise_for_status()
        return response.json()

    def _validate_repository(self, owner: str, repo: str):
        if not owner or not repo:
            raise ValueError("Owner or repo not provided")

    async def __aenter__(self):
        await self.client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.client.__aexit__(exc_type, exc_value, traceback)
