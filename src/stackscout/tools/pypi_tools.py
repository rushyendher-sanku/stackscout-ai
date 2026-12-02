from stackscout.clients.pypi import PyPIClient
from stackscout.models.internal.package_info import PackageInfo


class PyPITools:
    def __init__(self, client: PyPIClient):
        self.client = client

    async def get_package_info(self, package: str, version: str | None = None) -> PackageInfo:
        """Get PyPI metadata for the latest package release or a specified version."""
        return await self.client.get_package_info(package, version=version)
