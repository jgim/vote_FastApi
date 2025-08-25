from datetime import datetime, timedelta, timezone
from typing import Any, Mapping
import jwt
from jwt import InvalidTokenError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from bson import ObjectId

from app.core.config import settings
from app.db.mongo import db

bearer = HTTPBearer(auto_error=False)

def create_access_token(user_id: str, username: str, role: str = "user", ttl_seconds: int = 3600) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

async def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Mapping[str, Any]:
    if not creds:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(
            creds.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            leeway=30,
        )
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    key = ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id
    user = await db().users.find_one({"_id": key})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user