from fastapi.testclient import TestClient

from app.main import create_app
from conftest import add_book


def _count_books(client):
    res = client.get("/api/books")
    assert res.status_code == 200
    return len(res.json()["books"])


def _count(client):
    res = client.get("/api/books")
    assert res.status_code == 200
    return len(res.json()["books"])


def _books(client):
    return client.get("/api/books").json()["books"]


def test_AC_002_01_registered_book_listed_as_available(tmp_path, monkeypatch):
    monkeypatch.setenv("BOOKS_DB_PATH", str(tmp_path / "a04_register.db"))
    with TestClient(create_app()) as client:
        before = client.get("/api/books")
        assert before.status_code == 200
        assert before.json()["books"] == []

        res = client.post("/api/books", json={"title": "클린 코드", "author": "로버트 C. 마틴"})
        assert res.status_code == 201, res.text
        created = res.json()
        assert isinstance(created["id"], int)
        assert created["title"] == "클린 코드"
        assert created["author"] == "로버트 C. 마틴"
        assert created["status"] == "대여 가능"
        assert created["borrower_name"] is None
        assert created["due_on"] is None

        listed = client.get("/api/books")
        assert listed.status_code == 200
        books = listed.json()["books"]
        assert len(books) == 1
        book = books[0]
        assert book["id"] == created["id"]
        assert book["title"] == "클린 코드"
        assert book["author"] == "로버트 C. 마틴"
        assert book["status"] == "대여 가능"
        assert book["borrower_name"] is None
        assert book["due_on"] is None


def test_AC_002_02_empty_title_not_registered(client, db_path):
    import sqlite3

    # 기존 책이 하나 있는 상태에서 제목이 비어 있는 등록 요청을 보낸다.
    existing = add_book(client, "기존 책", "기존 저자")
    assert _count_books(client) == 1

    empty_title_bodies = [
        {"title": ""},
        {"title": "   "},
        {"title": "\t\n "},
        {"title": None},
        {"author": "저자만 있음"},
        {"title": "", "author": "김철수"},
        {"title": "   ", "author": "김철수"},
    ]

    for body in empty_title_bodies:
        res = client.post("/api/books", json=body)
        assert res.status_code == 422, (body, res.text)
        assert res.json()["detail"] == "제목을 입력해 주세요", body

    # 목록에는 기존 책만 남아 있어야 한다.
    books = client.get("/api/books").json()["books"]
    assert len(books) == 1
    assert books[0]["id"] == existing["id"]
    assert books[0]["title"] == "기존 책"

    # DB에도 새 행이 저장되지 않아야 한다.
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT title, author FROM books").fetchall()
    finally:
        conn.close()
    assert rows == [("기존 책", "기존 저자")]

    # 제목을 입력해 다시 요청하면 등록된다.
    res = client.post("/api/books", json={"title": "새 책", "author": "김철수"})
    assert res.status_code == 201
    assert _count_books(client) == 2


def test_AC_002_03_empty_title_returns_title_required_message(client):
    cases = (
        {"title": "", "author": "김철수"},
        {"title": "   ", "author": "김철수"},
        {"author": "김철수"},
        {"title": None, "author": "김철수"},
    )
    for body in cases:
        res = client.post("/api/books", json=body)
        assert res.status_code == 422, (body, res.text)
        assert res.json()["detail"] == "제목을 입력해 주세요", body

    # 제목 없이 요청하면 책이 등록되지 않는다.
    listed = client.get("/api/books").json()["books"]
    assert listed == []


def test_AC_002_05_title_limited_to_100_chars(client):
    # 경계값: 정확히 100자는 등록된다.
    title_100 = "가" * 100
    res = client.post("/api/books", json={"title": title_100, "author": "저자"})
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["title"] == title_100
    assert len(body["title"]) == 100
    assert body["status"] == "대여 가능"

    # 101자는 거절되고 저장되지 않는다.
    res = client.post("/api/books", json={"title": "가" * 101, "author": "저자"})
    assert res.status_code == 422
    assert res.json()["detail"] == "제목은 100자 이하로 입력해 주세요"

    # 영문·혼합 문자도 글자 수 기준으로 제한한다.
    res = client.post("/api/books", json={"title": "a" * 150})
    assert res.status_code == 422
    assert res.json()["detail"] == "제목은 100자 이하로 입력해 주세요"

    # 거절된 요청은 목록에 추가되지 않는다.
    assert _count(client) == 1
    listed = client.get("/api/books").json()["books"]
    assert [b["title"] for b in listed] == [title_100]

    # 거절 후에도 100자 이하 제목으로 다시 등록할 수 있다.
    add_book(client, "나" * 99)
    assert _count(client) == 2


def test_AC_002_06_author_limited_to_50_chars(client):
    # 경계값: 정확히 50자 저자는 등록된다.
    author_50 = "가" * 50
    res_ok = client.post("/api/books", json={"title": "경계 책", "author": author_50})
    assert res_ok.status_code == 201, res_ok.text
    assert res_ok.json()["author"] == author_50
    assert res_ok.json()["status"] == "대여 가능"

    # 51자 저자는 422로 거절되고 안내 문구를 돌려준다.
    res_over = client.post("/api/books", json={"title": "초과 책", "author": "가" * 51})
    assert res_over.status_code == 422
    assert res_over.json()["detail"] == "저자는 50자 이하로 입력해 주세요"

    # 영문 51자도 같은 규칙으로 거절된다.
    res_over_ascii = client.post("/api/books", json={"title": "초과 책2", "author": "a" * 51})
    assert res_over_ascii.status_code == 422
    assert res_over_ascii.json()["detail"] == "저자는 50자 이하로 입력해 주세요"

    # 거절된 요청은 저장되지 않아 목록에는 50자 저자 책 한 권만 있다.
    books = _books(client)
    assert len(books) == 1
    assert books[0]["title"] == "경계 책"
    assert books[0]["author"] == author_50
    assert all(b["title"] not in ("초과 책", "초과 책2") for b in books)

    # 거절 후에도 50자 이하 저자로 다시 등록할 수 있다.
    retried = add_book(client, "초과 책", "가" * 50)
    assert retried["author"] == "가" * 50
    assert len(_books(client)) == 2


def test_AC_002_07_register_without_author(client):
    cases = [
        ("저자 없는 책 1", {"title": "저자 없는 책 1"}),
        ("저자 없는 책 2", {"title": "저자 없는 책 2", "author": None}),
        ("저자 없는 책 3", {"title": "저자 없는 책 3", "author": ""}),
        ("저자 없는 책 4", {"title": "저자 없는 책 4", "author": "   "}),
    ]
    created_ids = []
    for title, body in cases:
        res = client.post("/api/books", json=body)
        assert res.status_code == 201, res.text
        data = res.json()
        assert isinstance(data["id"], int)
        assert data["title"] == title
        assert data["author"] in (None, "")
        assert data["status"] == "대여 가능"
        assert data["borrower_name"] is None
        assert data["due_on"] is None
        created_ids.append(data["id"])

    assert len(set(created_ids)) == len(cases)

    listed = client.get("/api/books")
    assert listed.status_code == 200
    books = {b["id"]: b for b in listed.json()["books"]}
    assert len(books) == len(cases)
    for (title, _), book_id in zip(cases, created_ids):
        assert book_id in books
        book = books[book_id]
        assert book["title"] == title
        assert book["author"] in (None, "")
        assert book["status"] == "대여 가능"

    # 저자 없이 등록한 책도 정상적으로 대여할 수 있다.
    loan = client.post(f"/api/books/{created_ids[0]}/loans", json={"borrower_name": "홍길동"})
    assert loan.status_code == 201
    assert loan.json()["status"] == "대여 중"

    # 저자를 넣어 등록하는 것도 여전히 가능하다(선택 항목).
    with_author = add_book(client, "저자 있는 책", "김철수")
    assert with_author["author"] == "김철수"


def test_AC_002_08_whitespace_only_title_rejected_after_trim(client):
    # 앞뒤 공백을 빼면 빈 문자열이 되는 제목들은 등록되지 않아야 한다.
    whitespace_titles = [" ", "   ", "\t", "\n", " \t\n ", "\u3000" if "\u3000".strip() == "" else "  "]
    for title in whitespace_titles:
        res = client.post("/api/books", json={"title": title, "author": "김철수"})
        assert res.status_code == 422, (repr(title), res.text)
        assert res.json()["detail"] == "제목을 입력해 주세요"

    # 거절된 요청으로는 책이 하나도 저장되지 않는다.
    listed = client.get("/api/books")
    assert listed.status_code == 200
    assert listed.json()["books"] == []

    # 공백 제거 후 한 글자이면 등록된다(경계값).
    res = client.post("/api/books", json={"title": "  가  "})
    assert res.status_code == 201
    assert res.json()["title"] == "가"
    assert res.json()["status"] == "대여 가능"

    books = client.get("/api/books").json()["books"]
    assert len(books) == 1
    assert books[0]["title"] == "가"

    # 이후 정상 등록도 계속 가능하다.
    created = add_book(client, "파이썬 입문")
    assert created["title"] == "파이썬 입문"
    assert len(client.get("/api/books").json()["books"]) == 2
