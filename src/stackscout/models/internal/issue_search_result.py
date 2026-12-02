from pydantic import BaseModel, Field

from stackscout.models.internal.issue_info import IssueInfo

class IssueSearchResult(BaseModel):
    count: int = Field(validation_alias="total_count")
    incomplete_results: bool
    items: list[IssueInfo]