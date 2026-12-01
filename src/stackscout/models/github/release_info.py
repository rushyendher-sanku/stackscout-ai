from datetime import datetime
from pydantic import BaseModel

class ReleaseInfo(BaseModel):
    tag_name: str
    name: str | None
    published_at: datetime | None
    prerelease: bool
    body: str | None
    html_url: str
