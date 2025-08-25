from __future__ import annotations
from fastapi import APIRouter, Depends, Body, Header
from app.security.auth import get_current_user
from app.schemas.vote import EventCreate, CastVoteIn, IssueVotesIn
from app.services.vote_engine import VoteEngine

router = APIRouter(prefix="/vote", tags=["voting"])

@router.get("/events")
async def list_events():
    return await VoteEngine.list_events()

@router.get("/events/{event_id}")
async def event_detail(event_id: str, user=Depends(get_current_user)):
    return await VoteEngine.event_detail(user["_id"], event_id)

@router.get("/events/{event_id}/me")
async def my_status(event_id: str, user=Depends(get_current_user)):
    return await VoteEngine.voting_status(user["_id"], event_id)

@router.post("/events")
async def create_event(dto: EventCreate = Body(...), user=Depends(get_current_user)):
    return await VoteEngine.create_event(dto)

@router.post("/events/{event_id}/issue")
async def issue_votes(event_id: str, body: IssueVotesIn = Body(...), user=Depends(get_current_user)):
    return await VoteEngine.issue_votes(user["_id"], event_id, body.num_of_votes)

@router.post("/cast")
async def cast_vote(
    payload: CastVoteIn = Body(...),
    user=Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, convert_underscores=True),
):
    return await VoteEngine.cast_vote(user["_id"], payload, idempotency_key)