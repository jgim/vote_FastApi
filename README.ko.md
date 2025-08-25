<p align="right"><a href="README.md">English</a> | 한국어</p>


# FastAPI 투표 백엔드 (KOR)

이 프로젝트는 **이벤트 기반 투표 기능**을 빠르고 안정적으로 제공하는 **운영 지향(Production-minded) FastAPI 백엔드**입니다.  
웹/모바일 등 **어떤 클라이언트**에서도 쉽게 붙일 수 있도록 API 중심으로 설계되었습니다.

## 프로젝트 개요
- **목적**
  - 포트폴리오에서 “실전형 백엔드”를 보여줄 수 있는 참조 구현
  - 해커톤/MVP/사내 PoC에서 바로 가져다 쓸 수 있는 투표 서비스 베이스
- **추천 사용자**
  - **백엔드/풀스택 구직자**: 아이돔포턴시, 인덱스, 원자적 카운팅 등 운영 포인트를 어필하고 싶은 분
  - **스타트업/프로덕트 팀**: 웹/앱에 빠르게 **투표/경선/인기상/응원순위** 같은 기능을 붙여야 하는 팀
  - **교육/커뮤니티**: JWT, Mongo 모델링, 원자적 업데이트 패턴을 학습·시연하려는 분

## 기술 하이라이트
- **FastAPI + MongoDB(Motor)**: 비동기 I/O, 빠른 개발 경험
- **JWT 인증**: 데모용 토큰 발급으로 인증 흐름 최소 구성
- **아이돔포턴시(Idempotency)**: 재시도/중복 클릭에도 **정확히 1회만 반영**
- **원자적 카운팅**: 사용자 잔여표 차감 ↔ 후보 득표 증가, 실패 시 롤백
- **중첩 모델**: `event → sections → candidates` 한 문서에 관리, `$[c]` **arrayFilters**로 특정 후보만 증분

---

## 1) 설치
```bash
poetry install
cp .env.example .env
# .env 값(MONGODB_URI, JWT_SECRET 등) 수정
```

> 로컬 MongoDB가 없다면 Docker 사용:
> ```bash
> docker run -d --name mongo -p 27017:27017 mongo:6
> ```

## 2) 실행
```bash
poetry run uvicorn app.main:app --reload
```
- 문서(Swagger): http://localhost:8000/docs

## 3) 라우트
- `POST /auth/signup` — 데모용 회원가입 → JWT 발급  
- `POST /auth/dev-login` — 데모용 로그인(기존 계정으로 토큰 재발급)  
- `GET /auth/me` — 내 정보/잔여표 확인(토큰 검증)

- `GET /vote/events` — 진행 중 이벤트 목록  
- `GET /vote/events/{event_id}` — 이벤트 상세 + 내 잔여표(인증)  
- `GET /vote/events/{event_id}/me` — 내 잔여표만(인증)  
- `POST /vote/events` — 이벤트 생성(인증, 관리자 체크 TODO)  
- `POST /vote/events/{event_id}/issue` — 현재 사용자에게 표 N장 발급(기본 10)  
- `POST /vote/cast` — 투표(헤더 `Idempotency-Key`로 재전송 안전)

## 4) 요청/응답 예시
**투표 요청**
```json
{
  "event_id": "<ObjectId>",
  "candidate_id": "<ObjectId>"
}
```
헤더: `Authorization: Bearer <token>`, `Idempotency-Key: <uuid>`(선택)

**투표 응답**
```json
{
  "message": "Vote successfully cast",
  "section_title": "여우주연상",
  "candidate_id": "...",
  "current_votes": 12,
  "remaining_votes": 9,
  "idempotent": false
}
```

## 5) 데이터 모델 (컬렉션)
- `vote_events`: 이벤트 문서(중첩) — `sections[].candidates[]`
- `user_votes`: 사용자×이벤트 **잔여표 카운터**
- `vote_logs`: (선택) 아이돔포턴시 키 로그 `(userId,eventId,key)` 유니크 인덱스

## 6) 설계 포인트
- **아이돔포턴시**: `vote_logs`의 `(user,event,key)` 유니크 인덱스로 재전송/중복 클릭에도 정확히 1회 반영
- **원자성**: 잔여표 차감 ↔ 후보 표 증가 단계 처리, 실패 시 롤백  
  - 강한 원자성을 원하면 MongoDB Replica Set + 트랜잭션 적용
- **성능**: `$[c]` arrayFilters로 **해당 후보만 +1**
- **보안**: 데모용 JWT(운영에선 OAuth/Firebase/Auth0 등으로 교체 권장)

## 7) 클라이언트 연동 팁 (웹/모바일 공통)
- 투표 시 **항상** `Idempotency-Key`(예: `uuid.v4()`)를 보내 재시도를 안전하게
- JSON 필드/HTTP 코드의 **일관성**을 유지해 프론트 수정 최소화

## 8) 테스트
- `tests/test_voting.py` 참고 (httpx AsyncClient 스모크 테스트)

## 9) 운영 체크리스트
- 레이트리밋(예: Redis) / WAF 규칙
- 관리자 대시보드(페이지네이션/CSV)
- 구조적 로깅 + Prometheus 메트릭
- Dockerfile + CI(ruff, pytest)