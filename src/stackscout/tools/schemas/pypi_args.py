from pydantic import BaseModel, ConfigDict, Field

class PackageInfoArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    package: str = Field(description="Package name")
    version: str | None = Field(default=None, description="Package version")
