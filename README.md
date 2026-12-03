# 사내 도서 대여 서비스

오르빗팀(김하나, 이두리)이 만드는 사내 도서 대여 웹 서비스입니다.
직원이 사내 책장의 책을 검색해 바로 빌리고 반납하게 해서, 누가 어떤 책을 가지고 있는지 항상 알 수 있게 합니다.
빌린 사람과 반납 예정일(빌린 날 + 14일)이 기록으로 남고, 반납한 대여 기록도 지우지 않고 반납일과 함께 보관합니다.

## 구현한 기능

| ID | 이름 | 내용 |
|----|------|------|
| FEAT-001 | 도서 목록 보기 | 제목·저자·대여 상태 표시, 제목 검색(영문 대소문자 무시), 결과 없으면 "찾는 책이 없습니다" |
| FEAT-002 | 도서 등록 | 제목(필수, 공백 제거 후 1~100자)과 저자(선택, 50자 이하)로 등록. 등록하면 '대여 가능' |
| FEAT-003 | 도서 대여 | 빌리는 사람 이름(필수, 공백 제거 후 1~20자)으로 대여. 반납 예정일 = 대여일 + 14일. 이미 대여 중이면 409 |
| FEAT-004 | 도서 반납 | 대여 중인 책을 반납하면 '대여 가능'. 대여 가능한 책은 반납할 수 없음(409) |

범위 밖: 로그인, 예약 대기, 연체 알림, 책 삭제와 수정.

## 기술 스택

- 백엔드: Python, FastAPI
- 화면: React (Vite로 빌드)
- 데이터베이스: SQLite
- 배포: Docker 다단계 빌드(화면 빌드 결과를 같은 이미지에 넣어 FastAPI가 `/`에서 제공)

## 폴더 구조

```
.
├── Dockerfile               # 서버+화면 다단계 빌드
├── requirements.txt         # Python 패키지(pytest 포함)
├── app/
│   ├── main.py              # FastAPI 앱, /health, /version, 정적 화면 서빙
│   ├── db.py                # SQLite 연결, 스키마, 트랜잭션
│   ├── schemas.py           # 입력 검증과 오류 문구
│   ├── routers/books.py     # /api/books 엔드포인트
│   └── services/rental.py   # 대여·반납 로직
├── frontend/                # React 화면 (SCR-001 도서 목록, SCR-002 도서 등록)
└── tests/                   # pytest 테스트
```

## 설치·실행

### Docker

```bash
docker build -t book-rental --build-arg GIT_SHA=local .
docker run --rm -p 8000:8000 -v book-rental-data:/data book-rental
```

### 로컬 (Python 3.9 이상, Node 18 이상)

```bash
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

접속 주소: http://localhost:8000

- API: `GET/POST /api/books`, `POST /api/books/{id}/loans`, `POST /api/books/{id}/return`
- `GET /health` → `{"status":"ok"}`, `GET /version` → `{"sha": GIT_SHA 값}`

## 테스트

```bash
pip install -r requirements.txt
python -m pytest
```

## 환경변수

| 이름 | 설명 |
|------|------|
| BOOKS_DB_PATH | SQLite 파일 경로 (없으면 기본값 사용) |
| FRONTEND_DIST | React 빌드 결과 폴더 (없으면 frontend/dist) |
| GIT_SHA | `/version`이 돌려주는 값 |
| APP_TIMEZONE | 대여일 기준 시간대 (없으면 Asia/Seoul) |
