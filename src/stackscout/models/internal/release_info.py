from datetime import datetime
from pydantic import BaseModel, Field

class ReleaseInfo(BaseModel):
    tag: str = Field(validation_alias="tag_name")
    name: str | None
    published_at: datetime | None
    prerelease: bool
    release_notes: str | None = Field(max_length=2000, validation_alias="body")
    url: str | None = Field(max_length=2000, validation_alias="html_url")
