from datetime import datetime
from pydantic import BaseModel

class CommitUser(BaseModel):
    name: str
    date: datetime

class CommitInfo(BaseModel):
    author: CommitUser
    committer: CommitUser
    message: str

class RepositoryCommitInfo(BaseModel):
    sha: str
    commit: CommitInfo
    html_url: str
