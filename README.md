<p align="right">English | <a href="README.ko.md">한국어</a></p>

# FastAPI Voting Backend (ENG)

A **production-minded FastAPI backend** that provides **event-based voting** with reliability.  
It’s **client-agnostic**—works equally well with web or mobile applications.

## Project Overview
- **Purpose**
  - Portfolio-ready reference that demonstrates real-world backend patterns
  - Drop-in base for hackathons, MVPs, and internal PoCs that need voting
- **Who is it for**
  - **Backend/Full-stack job seekers** showcasing idempotency, indexing, and atomic counters
  - **Startup/product teams** adding polls/awards/fan-ranking features quickly to web/apps
  - **Education & communities** learning JWT, Mongo data modeling, and atomic updates

## Technical Highlights
- **FastAPI + MongoDB (Motor)** for async performance and developer speed
- **JWT auth** as a minimal, demo-friendly auth flow
- **Idempotency** so retries/double-clicks have **exactly-once** effect
- **Atomic counters**: decrement remaining votes ↔ increment candidate, with rollback on failure
- **Nested model**: `event → sections → candidates` in a single doc; `$[c]` **arrayFilters** to bump only the target candidate

---

## 1) Installation
```bash
poetry install
cp .env.example .env
# Edit .env (MONGODB_URI, JWT_SECRET, etc.)
```

> If you don’t have MongoDB locally, use Docker:
> ```bash
> docker run -d --name mongo -p 27017:27017 mongo:6
> ```

## 2) Run
```bash
poetry run uvicorn app.main:app --reload
```
- Docs (Swagger): http://localhost:8000/docs

## 3) Routes
- `POST /auth/signup` — demo signup → issues a JWT  
- `POST /auth/dev-login` — demo login (re-issues a token for an existing user)  
- `GET /auth/me` — check my info / remaining votes (token sanity)

- `GET /vote/events` — list active events  
- `GET /vote/events/{event_id}` — event detail + my remaining votes (auth)  
- `GET /vote/events/{event_id}/me` — my remaining votes only (auth)  
- `POST /vote/events` — create an event (auth, admin check TODO)  
- `POST /vote/events/{event_id}/issue` — issue N votes to current user (default 10)  
- `POST /vote/cast` — cast a vote (use `Idempotency-Key` header for safe retries)

## 4) Request / Response Examples
**Vote request**
```json
{
  "event_id": "<ObjectId>",
  "candidate_id": "<ObjectId>"
}
```
Headers: `Authorization: Bearer <token>`, `Idempotency-Key: <uuid>` (optional)

**Vote response**
```json
{
  "message": "Vote successfully cast",
  "section_title": "Best Actress",
  "candidate_id": "...",
  "current_votes": 12,
  "remaining_votes": 9,
  "idempotent": false
}
```

## 5) Data Model (Collections)
- `vote_events`: event document with nested `sections[].candidates[]`
- `user_votes`: per-user, per-event remaining vote counter
- `vote_logs`: (optional) idempotency log unique on `(userId,eventId,key)`

## 6) Design Highlights
- **Idempotency** via `vote_logs` unique `(user,event,key)` → exactly-once effect on retries
- **Atomicity**: decrement remaining votes then increment candidate; roll back on failure  
  - For strict guarantees, use MongoDB Replica Set + transactions
- **Performance**: `$[c]` arrayFilters to increment **only the intended candidate**
- **Security**: demo JWT; swap to OAuth/Firebase/Auth0 in production

## 7) Client Integration Tips (Web/Mobile)
- Send an `Idempotency-Key` (e.g., `uuid.v4()`) **with every vote** to make retries safe
- Keep JSON and HTTP codes stable to minimize frontend changes

## 8) Tests
- See `tests/test_voting.py` (smoke test with httpx AsyncClient)

## 9) Ops Checklist
- Rate limiting (e.g., Redis) / WAF rules
- Admin dashboard (pagination/CSV export)
- Structured logging + Prometheus metrics
- Dockerfile + CI (ruff, pytest)