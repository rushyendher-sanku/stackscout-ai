import re

from stackscout.clients.base_async_client import BaseAsyncClient
from stackscout.models.errors import InvalidClientArguments
from stackscout.models.ratelimit.RetryPolicy import RetryPolicy
from stackscout.models.internal.package_info import PackageInfo


class PyPIClient(BaseAsyncClient):
    provider = "PyPI"
    _PACKAGE_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
    _VERSION = re.compile(r"[vV]?[0-9][A-Za-z0-9.!+_-]*")

    def __init__(self, timeout: float = 10, *, retry_policy: RetryPolicy | None = None):
        super().__init__(
            endpoint="https://pypi.org",
            timeout=timeout,
            headers={},
            retry_policy=retry_policy if retry_policy is not None else RetryPolicy(),
        )

    async def get_package_info(
        self, package: str, version: str | None = None
    ) -> PackageInfo:
        self._validate_package(package)
        self._validate_version(version)

        path = f"/pypi/{package}"
        if version is not None:
            path += f"/{version}"

        response = await self._get(f"{path}/json")
        return PackageInfo.model_validate(response)

    def _validate_package(self, package: str) -> None:
        if not isinstance(package, str) or not self._PACKAGE_NAME.fullmatch(package):
            raise InvalidClientArguments("Invalid PyPI package name")

    def _validate_version(self, version: str | None) -> None:
        if version is not None and (
            not isinstance(version, str) or not self._VERSION.fullmatch(version)
        ):
            raise InvalidClientArguments("Invalid PyPI version")
