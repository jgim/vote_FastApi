from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.mongo import db
from app.core.config import settings
from app.security.auth import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

class SignupIn(BaseModel):
    username: str

@router.post("/signup")
async def signup(payload: SignupIn):
    if not settings.ALLOW_SELF_SIGNUP:
        raise HTTPException(status_code=403, detail="Signups disabled")

    uid = payload.username
    if await db().users.find_one({"_id": uid}):
        raise HTTPException(status_code=409, detail="User already exists")

    await db().users.insert_one({
        "_id": uid,
        "username": payload.username,
        "role": "user",
        "created_at": datetime.now(timezone.utc),
    })
    token = create_access_token(user_id=uid, username=payload.username)
    return {"access_token": token, "token_type": "bearer"}

class DevLoginIn(BaseModel):
    user_id: str

@router.post("/dev-login")
async def dev_login(payload: DevLoginIn):
    user = await db().users.find_one({"_id": payload.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    token = create_access_token(user_id=user["_id"], username=user["username"], role=user.get("role", "user"))
    return {"access_token": token, "token_type": "bearer"}

@router.get("/me")
async def me(user: dict):
    return {
        "_id": user["_id"],
        "username": user["username"],
        "role": user.get("role", "user"),
    }