import asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None
_lock = asyncio.Lock()

async def connect() -> None:
    global _client, _db
    if _client and _db:
        return
    async with _lock:
        if _client is None:
            _client = AsyncIOMotorClient(settings.MONGODB_URI)
        _db = _client[settings.MONGODB_DB]

def close() -> None:
    global _client, _db
    if _client:
        _client.close()
    _client = None
    _db = None

def db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialized. Call connect() first.")
    return _db