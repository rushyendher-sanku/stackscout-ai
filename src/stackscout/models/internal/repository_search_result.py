from pydantic import BaseModel, Field

from stackscout.models.internal.repository_info import RepositoryInfo


class RepositorySearchResult(BaseModel):
    count: int = Field(validation_alias="total_count")
    incomplete_results: bool
    items: list[RepositoryInfo]