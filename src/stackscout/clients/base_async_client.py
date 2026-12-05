import asyncio
import math
import random
import time
from datetime import UTC
from email.utils import parsedate_to_datetime
from ssl import SSLCertVerificationError
from typing import Self

import httpx

from stackscout.models.ratelimit.RetryPolicy import RetryPolicy
from stackscout.models.ratelimit import RateLimitError

_RETRYABLE_STATUS_CODES = {408, 500, 502, 503, 504}
_REQUEST_ERRORS = (
    httpx.HTTPStatusError,
    httpx.TimeoutException,
    httpx.ConnectError,
    httpx.ReadError,
    httpx.WriteError,
    httpx.RemoteProtocolError,
)


class BaseAsyncClient:
    provider = "API"

    def __init__(
            self,
            endpoint: str,
            timeout: float = 10.0,
            headers: dict[str, str] | None = None,
            limits: httpx.Limits | None = None,
            retry_policy: RetryPolicy | None = None,
    ):
        self.endpoint = endpoint
        self.timeout = timeout
        self.headers = headers
        self.retry_policy = retry_policy
        if not limits:
            limits = httpx.Limits(max_connections=10, max_keepalive_connections=5, keepalive_expiry=30)
        self.limits = limits

        # Client initialization
        self.client = httpx.AsyncClient(
            base_url=self.endpoint,
            timeout=self.timeout,
            headers=self.headers,
            limits = self.limits
        )

    async def _get(self, path: str, params: dict | None = None):
        if not path:
            raise ValueError("Path not provided")

        policy = self.retry_policy
        if policy is None:
            response = await self._get_response(path, params)
        else:
            response = await self._get_with_retries(path, params, policy)
        return response.json()

    async def _get_response(self, path: str, params: dict | None) -> httpx.Response:
        response = await self.client.get(url=path, params=params)
        self._raise_for_status(response)
        return response

    def _raise_for_status(self, response: httpx.Response) -> None:
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            rate_limit = self._rate_limit_error(response)
            if rate_limit is not None:
                raise rate_limit from error
            raise

    def _rate_limit_error(self, response: httpx.Response) -> RateLimitError | None:
        if response.status_code != 429:
            return None
        return RateLimitError(
            self.provider,
            self._retry_after(response),
            f"{self.provider} is temporarily unavailable due to rate limiting.",
        )

    async def _get_with_retries(
        self, path: str, params: dict | None, policy: RetryPolicy
    ) -> httpx.Response:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.timeout
        request_timeout = asyncio.timeout_at(deadline)
        last_error: httpx.HTTPError | None = None
        backoff = min(policy.base_delay, policy.max_delay)
        attempt = 1
        try:
            async with request_timeout:
                while True:
                    try:
                        return await self._get_response(path, params)
                    except _REQUEST_ERRORS as error:
                        if attempt >= policy.max_attempts:
                            raise
                        minimum_delay = self._retry_delay(error)
                        if minimum_delay is None:
                            raise
                        delay = random.uniform(0, backoff) if policy.jitter else backoff
                        delay = max(delay, minimum_delay)
                        if loop.time() + delay >= deadline:
                            raise
                        last_error = error
                        await asyncio.sleep(delay)
                        if loop.time() >= deadline:
                            raise
                        attempt += 1
                        backoff = min(backoff * 2, policy.max_delay)
        except TimeoutError:
            if not request_timeout.expired():
                raise
            if last_error is not None:
                raise last_error from None
            raise httpx.ReadTimeout("The API request exceeded its deadline.") from None

    def _retry_delay(self, error: httpx.HTTPError) -> float | None:
        if isinstance(error, httpx.HTTPStatusError):
            return self._retry_delay_for_response(error.response)
        cause = error.__cause__
        while cause is not None:
            if isinstance(cause, SSLCertVerificationError):
                return None
            cause = cause.__cause__
        return 0.0

    def _retry_delay_for_response(self, response: httpx.Response) -> float | None:
        if response.status_code not in _RETRYABLE_STATUS_CODES:
            return None
        return self._retry_after(response) or 0.0

    @staticmethod
    def _retry_after(response: httpx.Response) -> float | None:
        value = response.headers.get("Retry-After")
        if value is None:
            return None
        try:
            delay = float(value)
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=UTC)
                delay = retry_at.timestamp() - time.time()
            except (ValueError, OverflowError, OSError):
                return None
        return max(0.0, delay) if math.isfinite(delay) else None

    async def __aenter__(self) -> Self:
        await self.client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.client.__aexit__(exc_type, exc_value, traceback)
