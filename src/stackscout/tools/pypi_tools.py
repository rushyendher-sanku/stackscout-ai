from itertools import islice

from stackscout.clients.pypi import PyPIClient
from stackscout.config import MAX_TOOL_RESULT_ITEMS
from stackscout.models.internal.external_description import truncate_description
from stackscout.models.internal.package_info import PackageInfo


class PyPITools:
    def __init__(self, client: PyPIClient):
        self.client = client

    async def get_package_info(self, package: str, version: str | None = None) -> PackageInfo:
        """Get PyPI metadata for the latest package release or a specified version."""
        result = await self.client.get_package_info(package, version=version)
        summary, license_text = result.summary, result.license
        dependencies, project_urls = result.dependencies, result.project_urls
        return result.model_copy(update={
            "summary": truncate_description(summary),
            "license": truncate_description(license_text),
            "dependencies": dependencies[:MAX_TOOL_RESULT_ITEMS] if dependencies is not None else None,
            "project_urls": (
                dict(islice(project_urls.items(), MAX_TOOL_RESULT_ITEMS)) if project_urls is not None else None
            ),
        })
