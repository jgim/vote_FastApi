from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl, ConfigDict, constr, field_validator

NonEmptyStr = constr(min_length=1, strip_whitespace=True)

class CandidateCreate(BaseModel):
    name: NonEmptyStr
    category: NonEmptyStr
    image_url: HttpUrl
    work_title: NonEmptyStr

class SectionCreate(BaseModel):
    title: NonEmptyStr
    candidates: list[CandidateCreate]

    @field_validator("candidates")
    @classmethod
    def _non_empty_candidates(cls, v: list[CandidateCreate]) -> list[CandidateCreate]:
        if not v:
            raise ValueError("Section must have at least one candidate")
        return v

class EventCreate(BaseModel):
    title: NonEmptyStr
    subtitle: Optional[str] = None
    description: Optional[str] = None
    event_message: Optional[str] = None
    option_message: Optional[str] = None
    start_at: datetime
    end_at: datetime
    sections: list[SectionCreate]

    @field_validator("start_at", "end_at")
    @classmethod
    def _ensure_tz(cls, dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    @field_validator("end_at")
    @classmethod
    def _end_after_start(cls, end_at: datetime, info) -> datetime:
        start_at = info.data.get("start_at")
        if start_at and end_at <= start_at:
            raise ValueError("end_at must be later than start_at")
        return end_at

class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    candidate_id: str
    name: str
    image_url: HttpUrl
    work_title: str
    current_votes: int = 0


class SectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    section_id: str
    title: str
    candidates: list[CandidateOut]

class EventListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: str
    title: str
    event_message: Optional[str] = None
    option_message: Optional[str] = None
    start_at: datetime
    end_at: datetime

class EventDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: str
    title: str
    subtitle: Optional[str] = None
    description: Optional[str] = None
    start_at: datetime
    end_at: datetime
    remaining_votes: int
    sections: list[SectionOut]

class UserVotingStatusOut(BaseModel):
    event_id: str
    remaining_votes: int

class CastVoteIn(BaseModel):
    event_id: str
    candidate_id: str

class CastVoteOut(BaseModel):
    message: str
    section_title: str
    candidate_id: str
    current_votes: int
    remaining_votes: int
    idempotent: bool = False

class IssueVotesIn(BaseModel):
    event_id: str
    num_of_votes: int = Field(10, ge=1, le=100)

class SectionAddIn(BaseModel):
    title: NonEmptyStr

class CandidateAddIn(BaseModel):
    name: NonEmptyStr
    category: NonEmptyStr
    image_url: HttpUrl
    work_title: NonEmptyStr