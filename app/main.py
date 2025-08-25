from __future__ import annotations
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.db.mongo import connect, close
from app.api.routes import auth, voting
from app.services.vote_engine import VoteEngine
from app.core.settings import get_settings  # settings.py에 get_settings() 있다고 가정


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect()
    await VoteEngine.ensure_indexes()
    try:
        yield
    finally:
        await close()


def create_app() -> FastAPI:
    settings = get_settings()

    # 운영에선 문서 닫기(필요시 ENV 플래그로 제어)
    docs_url = "/docs" if settings.ALLOW_DEV_LOGIN else None
    redoc_url = "/redoc" if settings.ALLOW_DEV_LOGIN else None

    app = FastAPI(
        title="Voting API",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )

    # CORS: 자격증명 허용 시 와일드카드 금지
    if settings.CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    else:
        # 허용 출처 미설정 → 공개 API면 credentials 금지
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # 간단 압축
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    # 라우터
    app.include_router(auth.router)
    app.include_router(voting.router)

    # 헬스 체크
    @app.get("/healthz", tags=["_"])
    async def healthz():
        return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}

    return app


app = create_app()