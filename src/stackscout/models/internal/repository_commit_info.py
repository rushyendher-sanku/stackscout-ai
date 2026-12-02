from datetime import datetime
from pydantic import BaseModel, Field, AliasPath

class RepositoryCommitInfo(BaseModel):
    sha: str
    message: str = Field(validation_alias=AliasPath("commit", "message"))
    author_name: str = Field(validation_alias=AliasPath("commit", "author", "name"))
    authored_at: datetime = Field(validation_alias=AliasPath("commit", "author", "date"))
    committed_at: datetime = Field(validation_alias=AliasPath("commit", "committer", "date"))
    url: str = Field(validation_alias="html_url")
