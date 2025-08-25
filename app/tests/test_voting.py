import pytest
from httpx import AsyncClient
from app.main import app
from app.db.mongo import connect, db, close

@pytest.mark.asyncio
async def test_voting_flow():
    await connect()
    for c in ("users", "vote_events", "user_votes", "vote_logs"):
        await db()[c].delete_many({})

    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.post("/auth/signup", json={"username": "dev"})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        body = {
            "title":"영화제 인기상",
            "start_at":"2025-08-01T00:00:00Z",
            "end_at":"2025-12-31T00:00:00Z",
            "sections":[{"title":"여우주연상","candidates":[{"name":"A","category":"f","image_url":"u","work":"w"}]}]
        }
        r = await ac.post("/vote/events", json=body, headers=headers)
        assert r.status_code == 200, r.text
        ev_id = r.json()["_id"]
        cand_id = r.json()["sections"][0]["candidates"][0]["_id"]

        r = await ac.post(f"/vote/events/{ev_id}/issue", json={"event_id": ev_id, "num_of_votes": 10}, headers=headers)
        assert r.status_code == 200, r.text

        idem = {**headers, "Idempotency-Key": "k1"}
        r = await ac.post("/vote/cast", json={"event_id": ev_id, "candidate_id": cand_id}, headers=idem)
        assert r.status_code == 200, r.text
        first = r.json()

        r = await ac.post("/vote/cast", json={"event_id": ev_id, "candidate_id": cand_id}, headers=idem)
        assert r.status_code == 200, r.text
        second = r.json()

        assert second["idempotent"] is True
        assert second["current_votes"] == first["current_votes"]

    close()