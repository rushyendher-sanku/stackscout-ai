from pydantic import BaseModel

from stackscout.models.github.issue_info import IssueInfo


class IssueSearchResult(BaseModel):
    total_count: int
    incomplete_results: bool
    items: list[IssueInfo]