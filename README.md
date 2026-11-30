프로젝트 A — 헬스장 PT 수업 예약 API
상황
동네 헬스장이 전화로 받던 PT(개인 트레이닝) 예약을 서버로 옮기려고 한다. 관리자는 트레이너를 등록하고, 회원은 원하는 트레이너의 시간을 예약하고 취소한다.

0. 공통 조건
항목	내용
도구	Python + FastAPI + Pydantic. 추가 패키지 금지 (python-dotenv는 허용)
저장	메모리 (DB·파일 저장 금지)
진입점	app/main.py 안의 app
관리자 토큰	환경 변수 ADMIN_TOKEN에서 읽는다. 요청 헤더 X-Admin-Token
에러 응답	모든 에러는 {"code": "...", "message": "..."}
입력 형식 오류	422 + code: "INVALID_INPUT"
1. 트레이너
POST /trainers — 트레이너 등록 (관리자만)
{ "name": "김코치", "specialty": "WEIGHT" }
항목	규칙
name	문자열 1–20자
specialty	"WEIGHT", "PILATES", "YOGA" 중 하나
응답 201 → { "id": 1, "name": "김코치", "specialty": "WEIGHT" }

경우	상태	code
토큰 없음	401	UNAUTHORIZED
토큰 틀림	403	FORBIDDEN
GET /trainers?specialty=YOGA — 트레이너 목록 (specialty는 선택)
GET /trainers/{trainer_id} — 한 명 / 없으면 404 TRAINER_NOT_FOUND
2. 예약
POST /bookings — PT 예약
{ "trainer_id": 1, "member_name": "민수", "date": "2026-12-10", "hour": 18 }
응답 201

{ "id": 1, "trainer_id": 1, "member_name": "민수", "date": "2026-12-10", "hour": 18, "status": "BOOKED" }
규칙	내용	어기면
R1 운영 시간	hour는 정수 6 ≤ hour ≤ 21 (수업은 1시간, 21시 수업은 22시에 끝남)	422 INVALID_INPUT
R2 날짜	YYYY-MM-DD 실제 날짜	422 INVALID_INPUT
R3 이름	member_name 문자열 1–20자	422 INVALID_INPUT
R4 없는 트레이너	존재하지 않는 trainer_id	404 TRAINER_NOT_FOUND
R5 시간 중복	같은 트레이너·같은 날짜·같은 시간에 BOOKED 예약이 있으면 불가	409 SLOT_TAKEN
R6 하루 한도	한 회원은 같은 날짜에 BOOKED 예약 최대 2개	409 DAILY_LIMIT
경계 — 18시 예약이 있어도 같은 트레이너의 19시는 가능하다. 회원의 2번째 예약은 성공, 3번째는 409.

GET /bookings?trainer_id=1&date=2026-12-10 — 예약 목록 (둘 다 선택, 취소된 예약 포함)
GET /bookings/{booking_id} — 한 개 / 없으면 404 BOOKING_NOT_FOUND
DELETE /bookings/{booking_id} — 예약 취소
응답 204. 지우지 않고 status를 "CANCELED"로 바꾼다.

경우	상태	code
없는 예약	404	BOOKING_NOT_FOUND
이미 취소됨	409	ALREADY_CANCELED
취소된 시간은 다시 예약할 수 있고, 취소된 예약은 R6 하루 한도에 세지 않는다.

3. 로그
예약 생성·취소 시 INFO 로그: 예약 id, 트레이너 id
토큰, member_name은 로그에 남기지 않는다. print 대신 logging
4. 완료 기준
[ ] 모든 API가 /docs에서 동작한다
[ ] R1–R6을 일부러 어기면 표의 상태 · code가 나온다
[ ] 취소 후 같은 시간을 다시 예약할 수 있다
[ ] pytest 테스트가 규칙마다 1개 이상 있고 모두 통과한다
[ ] 토큰이 코드에 직접 적혀 있지 않다

5. 실행 방법
```powershell
# 1) 가상환경 (선택)
python -m venv .venv
.venv\Scripts\activate

# 2) 패키지 설치 (테스트까지 하려면 requirements-dev.txt)
pip install -r requirements-dev.txt

# 3) 관리자 토큰 설정: .env.example 을 .env 로 복사한 뒤 ADMIN_TOKEN 값을 바꾼다
copy .env.example .env

# 4) 서버 실행 → http://127.0.0.1:8000/docs
uvicorn app.main:app --reload

# 5) 테스트
pytest
```

파일 구성
```
app/
  main.py            진입점 (app), 로깅·에러 핸들러·라우터 등록
  config.py          .env 로드, ADMIN_TOKEN 읽기
  deps.py            X-Admin-Token 검사 (401/403)
  errors.py          AppError, {"code","message"} 에러 응답 변환
  schemas.py         Pydantic 모델 (R1–R3 입력 검증)
  store.py           메모리 저장소 (R4–R6, 취소)
  routers/
    trainers.py      /trainers
    bookings.py      /bookings (생성·취소 INFO 로그)
tests/               pytest (규칙별 테스트)
```