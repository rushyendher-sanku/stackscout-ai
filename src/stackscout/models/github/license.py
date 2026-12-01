from pydantic import BaseModel

class License(BaseModel):
    spdx_id: str | None