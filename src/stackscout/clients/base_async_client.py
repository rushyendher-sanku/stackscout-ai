from typing import Self

import httpx


class BaseAsyncClient:
    def __init__(
            self,
            endpoint: str,
            timeout: float = 10.0,
            headers: dict[str, str] | None = None
    ):
        self.endpoint = endpoint
        self.timeout = timeout
        self.headers = headers

        # Client initialization
        self.client = httpx.AsyncClient(
            base_url=self.endpoint,
            timeout=self.timeout,
            headers=self.headers
        )

    async def _get(self, path: str, params: dict | None = None):
        if not path:
            raise ValueError("Path not provided")

        response = await self.client.get(url=path, params=params)
        response.raise_for_status()
        return response.json()

    async def __aenter__(self) -> Self:
        await self.client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.client.__aexit__(exc_type, exc_value, traceback)
