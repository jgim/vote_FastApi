from __future__ import annotations
from typing import List, Dict, Any
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException

from app.db.mongo import db
from app.schemas.vote import (
    EventCreate, EventListItem, EventDetail,
    SectionOut, CandidateOut, UserVotingStatusOut,
    CastVoteIn, CastVoteOut,
)

class VoteEngine:
    @staticmethod
    async def ensure_indexes() -> None:
        await db().user_votes.create_index([("userId", 1), ("eventId", 1)], unique=True, name="uniq_user_event")
        await db().vote_events.create_index("startAt")
        await db().vote_events.create_index("endAt")
        await db().vote_logs.create_index([("userId", 1), ("eventId", 1), ("key", 1)], unique=True, name="uniq_vote_log")

    @staticmethod
    def _oid(id_str: str) -> ObjectId:
        if not ObjectId.is_valid(id_str):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        return ObjectId(id_str)

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    async def list_events() -> List[EventListItem]:
        now = VoteEngine._now()
        cur = db().vote_events.find(
            {"startAt": {"$lte": now}, "endAt": {"$gte": now}},
            {"eventMessage": 1, "optionMessage": 1, "startAt": 1, "endAt": 1},
        )
        out: List[EventListItem] = []
        async for ev in cur:
            out.append(EventListItem(
                event_id=str(ev["_id"]),
                event_message=ev.get("eventMessage", ""),
                option_message=ev.get("optionMessage", ""),
                start_date=ev.get("startAt"),
                end_date=ev.get("endAt"),
            ))
        return out

    @staticmethod
    async def create_event(dto: EventCreate) -> Dict[str, Any]:
        sections = []
        for s in dto.sections:
            c_docs = [{
                "_id": ObjectId(),
                "name": c.name,
                "category": c.category,
                "imageUrl": c.image_url,
                "work": c.work,
                "voteCount": 0,
            } for c in s.candidates]
            sections.append({"_id": ObjectId(), "title": s.title, "candidates": c_docs})
        doc = {
            "title": dto.title,
            "subtitle": dto.subtitle,
            "description": dto.description,
            "eventMessage": dto.event_message,
            "optionMessage": dto.option_message,
            "startAt": dto.start_at,
            "endAt": dto.end_at,
            "sections": sections,
        }
        res = await db().vote_events.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc

    @staticmethod
    async def event_detail(user_id: str, event_id: str) -> EventDetail:
        ev_id = VoteEngine._oid(event_id)
        ev = await db().vote_events.find_one({"_id": ev_id})
        if not ev:
            raise HTTPException(status_code=404, detail="Event not found")

        uid = VoteEngine._oid(user_id) if ObjectId.is_valid(user_id) else user_id
        uv = await db().user_votes.find_one({"userId": uid, "eventId": ev_id})
        remaining = int(uv.get("remainingVotes", 0)) if uv else 0

        sections: List[SectionOut] = []
        for s in ev.get("sections", []):
            candidates: List[CandidateOut] = []
            for c in s.get("candidates", []):
                candidates.append(CandidateOut(
                    candidate_id=str(c["_id"]),
                    name=c.get("name", ""),
                    image_url=c.get("imageUrl", ""),
                    work_title=c.get("work", ""),
                    current_votes=int(c.get("voteCount", 0)),
                ))
            sections.append(SectionOut(
                section_id=str(s["_id"]),
                section_title=s.get("title", ""),
                candidates=candidates,
            ))

        return EventDetail(
            event_id=str(ev["_id"]),
            title=ev.get("title", ""),
            subtitle=ev.get("subtitle", ""),
            description=ev.get("description", ""),
            start_date=ev.get("startAt"),
            end_date=ev.get("endAt"),
            remaining_votes=remaining,
            sections=sections,
        )

    @staticmethod
    async def voting_status(user_id: str, event_id: str) -> UserVotingStatusOut:
        ev_id = VoteEngine._oid(event_id)
        if not await db().vote_events.find_one({"_id": ev_id}):
            raise HTTPException(status_code=404, detail="Event not found")

        uid = VoteEngine._oid(user_id) if ObjectId.is_valid(user_id) else user_id
        uv = await db().user_votes.find_one({"userId": uid, "eventId": ev_id})
        remaining = int(uv.get("remainingVotes", 0)) if uv else 0
        return UserVotingStatusOut(event_id=str(ev_id), remaining_votes=remaining)

    @staticmethod
    async def issue_votes(user_id: str, event_id: str, num_of_votes: int) -> Dict[str, Any]:
        ev_id = VoteEngine._oid(event_id)
        if not await db().vote_events.find_one({"_id": ev_id}):
            raise HTTPException(status_code=404, detail="Event not found")

        uid = VoteEngine._oid(user_id) if ObjectId.is_valid(user_id) else user_id
        existing = await db().user_votes.find_one({"userId": uid, "eventId": ev_id})
        if existing:
            raise HTTPException(status_code=409, detail="User already has a vote record")

        doc = {"userId": uid, "eventId": ev_id, "remainingVotes": num_of_votes}
        res = await db().user_votes.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc

    @staticmethod
    async def cast_vote(user_id: str, payload: CastVoteIn, idempotency_key: str | None) -> CastVoteOut:
        ev_id = VoteEngine._oid(payload.event_id)
        ev = await db().vote_events.find_one({"_id": ev_id})
        if not ev:
            raise HTTPException(status_code=404, detail="Event not found")

        uid = VoteEngine._oid(user_id) if ObjectId.is_valid(user_id) else user_id
        cand_oid = VoteEngine._oid(payload.candidate_id)

        # idempotency
        idemp = False
        if idempotency_key:
            try:
                await db().vote_logs.insert_one({
                    "userId": uid, "eventId": ev_id, "key": idempotency_key, "at": datetime.now(timezone.utc),
                })
            except Exception:
                idemp = True

        if idemp:
            uv = await db().user_votes.find_one({"userId": uid, "eventId": ev_id})
            ev2 = await db().vote_events.find_one({"_id": ev_id})
            section_title, current_votes = "Unknown Section", 0
            for s in ev2.get("sections", []):
                for c in s.get("candidates", []):
                    if c.get("_id") == cand_oid:
                        section_title = s.get("title", "")
                        current_votes = int(c.get("voteCount", 0))
                        break
            remaining = int(uv.get("remainingVotes", 0)) if uv else 0
            return CastVoteOut(
                message="Idempotent replay",
                section_title=section_title,
                candidate_id=str(cand_oid),
                current_votes=current_votes,
                remaining_votes=remaining,
                idempotent=True,
            )

        # decrement remaining votes
        upd_uv = await db().user_votes.find_one_and_update(
            {"userId": uid, "eventId": ev_id, "remainingVotes": {"$gte": 1}},
            {"$inc": {"remainingVotes": -1}},
            return_document=True,
        )
        if not upd_uv:
            if idempotency_key:
                await db().vote_logs.delete_one({"userId": uid, "eventId": ev_id, "key": idempotency_key})
            raise HTTPException(status_code=400, detail="Not enough votes remaining")

        # increment candidate
        res = await db().vote_events.update_one(
            {"_id": ev_id},
            {"$inc": {"sections.$[].candidates.$[c].voteCount": 1}},
            array_filters=[{"c._id": cand_oid}],
        )
        if res.modified_count == 0:
            await db().user_votes.update_one({"userId": uid, "eventId": ev_id}, {"$inc": {"remainingVotes": 1}})
            if idempotency_key:
                await db().vote_logs.delete_one({"userId": uid, "eventId": ev_id, "key": idempotency_key})
            raise HTTPException(status_code=404, detail="Candidate not found")

        ev2 = await db().vote_events.find_one({"_id": ev_id})
        section_title, current_votes = "Unknown Section", 0
        for s in ev2.get("sections", []):
            for c in s.get("candidates", []):
                if c.get("_id") == cand_oid:
                    section_title = s.get("title", "")
                    current_votes = int(c.get("voteCount", 0))
                    break

        uv2 = await db().user_votes.find_one({"userId": uid, "eventId": ev_id})
        remaining = int(uv2.get("remainingVotes", 0)) if uv2 else 0

        return CastVoteOut(
            message="Vote successfully cast",
            section_title=section_title,
            candidate_id=str(cand_oid),
            current_votes=current_votes,
            remaining_votes=remaining,
            idempotent=False,
        )