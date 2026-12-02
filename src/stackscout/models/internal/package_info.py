from pydantic import AliasPath, BaseModel, Field


class PackageInfo(BaseModel):
    name: str = Field(validation_alias=AliasPath("info", "name"))
    version: str = Field(validation_alias=AliasPath("info", "version"))
    summary: str | None = Field(default=None, validation_alias=AliasPath("info", "summary"))
    requires_python: str | None = Field(
        default=None, validation_alias=AliasPath("info", "requires_python")
    )
    dependencies: list[str] | None = Field(
        default=None, validation_alias=AliasPath("info", "requires_dist")
    )
    license: str | None = Field(default=None, validation_alias=AliasPath("info", "license"))
    project_urls: dict[str, str] | None = Field(
        default=None, validation_alias=AliasPath("info", "project_urls")
    )
    package_url: str = Field(validation_alias=AliasPath("info", "package_url"))
