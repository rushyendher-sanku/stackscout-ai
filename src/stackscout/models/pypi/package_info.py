from pydantic import BaseModel


class PackageMetadata(BaseModel):
    name: str
    version: str
    summary: str | None = None
    requires_python: str | None = None
    requires_dist: list[str] | None = None
    license: str | None = None
    project_urls: dict[str, str] | None = None
    package_url: str


class PackageInfo(BaseModel):
    info: PackageMetadata
