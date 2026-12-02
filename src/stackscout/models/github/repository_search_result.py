from pydantic import BaseModel

from stackscout.models.github.repository_info import RepositoryInfo


class RepositorySearchResult(BaseModel):
    total_count: int
    incomplete_results: bool
    items: list[RepositoryInfo]