from typing import TypedDict, Literal
from datetime import datetime

UserRole = Literal["user", "admin"]

class UserDoc(TypedDict, total=False):
    _id: str
    username: str
    role: UserRole
    created_at: datetime

class CandidateDoc(TypedDict, total=False):
    _id: str
    name: str
    votes: int
    created_at: datetime

class VoteDoc(TypedDict, total=False):
    _id: str
    user_id: str
    candidate_id: str
    count: int
    idempotency_key: str
    created_at: datetime