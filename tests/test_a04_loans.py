import sqlite3
from datetime import date, timedelta

from conftest import add_book

from app.services import rental


def _loan(client, book_id, name="홍길동"):
    return client.post(f"/api/books/{book_id}/loans", json={"borrower_name": name})


def _loan_count(db_path):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    finally:
        conn.close()


def _loan_rows(db_path):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            "SELECT book_id, borrower_name, returned_on FROM loans ORDER BY id"
        ).fetchall()
    finally:
        conn.close()


def _book_view(client, book_id):
    res = client.get("/api/books")
    assert res.status_code == 200
    return next(b for b in res.json()["books"] if b["id"] == book_id)


def test_AC_003_01_borrow_sets_rented_with_borrower_and_due_date(client, db_path, monkeypatch):
    monkeypatch.setattr(rental, "today", lambda: date(2026, 3, 2))

    created = client.post("/api/books", json={"title": "파이썬 입문", "author": "김철수"})
    assert created.status_code == 201, created.text
    book = created.json()
    book_id = book["id"]

    # 대여 전에는 대여 가능 상태이고 빌린 사람과 반납 예정일이 없다.
    before = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)
    assert before["status"] == "대여 가능"
    assert before["borrower_name"] is None
    assert before["due_on"] is None

    res = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "홍길동"})
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["id"] == book_id
    assert body["title"] == "파이썬 입문"
    assert body["author"] == "김철수"
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == "홍길동"
    assert body["borrowed_on"] == "2026-03-02"
    assert body["due_on"] == "2026-03-16"

    # 목록에서도 대여 중 상태와 빌린 사람 이름, 반납 예정일이 보인다.
    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "홍길동"
    assert listed["due_on"] == "2026-03-16"

    # 대여 기록이 미반납 상태로 하나 저장된다.
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT book_id, borrower_name, borrowed_on, due_on, returned_on FROM loans"
        ).fetchall()
    finally:
        conn.close()
    assert rows == [(book_id, "홍길동", "2026-03-02", "2026-03-16", None)]


def test_AC_003_02_due_date_is_14_days_after_borrow_date(client, db_path, monkeypatch):
    # 달력 기준 계산을 확인하려고 월말·연말·윤년 경계를 포함한 날짜로 대여일을 고정한다.
    cases = [
        (date(2026, 3, 10), "2026-03-24"),
        (date(2026, 12, 20), "2027-01-03"),
        (date(2028, 2, 20), "2028-03-05"),
        (date(2027, 2, 20), "2027-03-06"),
    ]

    for borrowed_day, expected_due in cases:
        monkeypatch.setattr(rental, "today", lambda d=borrowed_day: d)
        book = add_book(client, f"책 {borrowed_day.isoformat()}")

        res = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "홍길동"})
        assert res.status_code == 201, res.text
        body = res.json()

        # 응답: 빌린 날과 반납 예정일(빌린 날 + 14일)
        assert body["status"] == "대여 중"
        assert body["borrowed_on"] == borrowed_day.isoformat()
        assert body["due_on"] == expected_due
        assert date.fromisoformat(body["due_on"]) - date.fromisoformat(body["borrowed_on"]) == timedelta(days=14)

        # 목록 조회에서도 같은 반납 예정일이 보인다.
        listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
        assert listed["status"] == "대여 중"
        assert listed["due_on"] == expected_due

        # 저장된 대여 기록에도 빌린 날 + 14일이 기록된다.
        conn = sqlite3.connect(db_path)
        try:
            row = conn.execute(
                "SELECT borrowed_on, due_on FROM loans WHERE book_id = ? AND returned_on IS NULL",
                (book["id"],),
            ).fetchone()
        finally:
            conn.close()
        assert row is not None
        assert row[0] == borrowed_day.isoformat()
        assert row[1] == expected_due


def test_AC_003_03_cannot_borrow_rented_book(client, db_path):
    book = add_book(client, "이미 대여 중인 책", "김철수")
    book_id = book["id"]

    first = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "갑"})
    assert first.status_code == 201, first.text
    first_body = first.json()
    assert first_body["status"] == "대여 중"
    assert first_body["borrower_name"] == "갑"

    second = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "을"})
    assert second.status_code == 409
    assert second.json()["detail"] == "이미 대여 중인 책입니다"

    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "갑"
    assert listed["due_on"] == first_body["due_on"]

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT borrower_name, returned_on FROM loans WHERE book_id = ?", (book_id,)
        ).fetchall()
    finally:
        conn.close()
    assert rows == [("갑", None)]


def test_AC_003_04_borrowing_rented_book_saves_no_loan(client, db_path):
    book = add_book(client, "이미 대여 중인 책")
    first = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "갑"})
    assert first.status_code == 201, first.text

    def loan_rows():
        conn = sqlite3.connect(db_path)
        try:
            return conn.execute(
                "SELECT id, book_id, borrower_name, borrowed_on, due_on, returned_on "
                "FROM loans ORDER BY id"
            ).fetchall()
        finally:
            conn.close()

    before = loan_rows()
    assert len(before) == 1

    res = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "을"})
    assert res.status_code == 409
    assert res.json()["detail"] == "이미 대여 중인 책입니다"

    after = loan_rows()
    assert after == before
    assert len(after) == 1
    assert after[0][2] == "갑"
    assert after[0][5] is None
    assert all(row[2] != "을" for row in after)

    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "갑"
    assert listed["due_on"] == first.json()["due_on"]


def test_AC_003_05_borrowing_rented_book_returns_already_rented_message(client):
    book = add_book(client, "이미 빌린 책")
    first = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "홍길동"})
    assert first.status_code == 201, first.text
    assert first.json()["status"] == "대여 중"

    res = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "김철수"})
    assert res.status_code == 409
    assert res.json()["detail"] == "이미 대여 중인 책입니다"

    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "홍길동"


def test_AC_003_07_missing_borrower_name_saves_no_loan(client, db_path):
    book = add_book(client, "대여 테스트 책")
    bodies = (
        {},
        {"borrower_name": ""},
        {"borrower_name": "   "},
        {"borrower_name": None},
    )
    for body in bodies:
        res = client.post(f"/api/books/{book['id']}/loans", json=body)
        assert res.status_code == 422, body
        assert res.json()["detail"] == "이름을 입력해 주세요"

    res = client.post(f"/api/books/{book['id']}/loans")
    assert res.status_code == 422

    conn = sqlite3.connect(db_path)
    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM loans WHERE book_id = ?", (book["id"],)
        ).fetchone()[0]
    finally:
        conn.close()
    assert count == 0

    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
    assert listed["status"] == "대여 가능"
    assert listed["borrower_name"] is None
    assert listed["due_on"] is None


def test_AC_003_08_missing_borrower_name_returns_name_required_message(client, db_path):
    book = add_book(client, "이름 없이 빌리려는 책")
    url = f"/api/books/{book['id']}/loans"

    missing_name_bodies = [
        {},
        {"borrower_name": ""},
        {"borrower_name": "   "},
        {"borrower_name": None},
    ]

    for body in missing_name_bodies:
        res = client.post(url, json=body)
        assert res.status_code == 422, f"body={body!r} -> {res.status_code} {res.text}"
        assert res.json()["detail"] == "이름을 입력해 주세요", f"body={body!r} -> {res.text}"

    # 본문 자체가 없는 요청도 같은 안내 문구를 돌려준다.
    res = client.post(url)
    assert res.status_code == 422, res.text
    assert res.json()["detail"] == "이름을 입력해 주세요"

    # 이름을 입력하지 않았으므로 대여 기록은 저장되지 않고 책은 대여 가능 상태로 남는다.
    assert _loan_count(db_path) == 0
    current = _book_view(client, book["id"])
    assert current["status"] == "대여 가능"
    assert current["borrower_name"] is None
    assert current["due_on"] is None


def test_AC_003_10_borrower_name_limited_to_20_chars(client, db_path):
    def loan(book_id, name):
        return client.post(f"/api/books/{book_id}/loans", json={"borrower_name": name})

    def loan_rows():
        conn = sqlite3.connect(db_path)
        try:
            return conn.execute(
                "SELECT book_id, borrower_name, returned_on FROM loans ORDER BY id"
            ).fetchall()
        finally:
            conn.close()

    def view_of(book_id):
        return next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)

    book = add_book(client, "이름 길이 검증용 책")
    book_id = book["id"]

    # 21자 이름은 거절되고 대여 기록이 저장되지 않는다.
    too_long = "가" * 21
    res = loan(book_id, too_long)
    assert res.status_code == 422, res.text
    assert res.json()["detail"] == "이름은 20자 이하로 입력해 주세요"
    assert loan_rows() == []
    current = view_of(book_id)
    assert current["status"] == "대여 가능"
    assert current["borrower_name"] is None
    assert current["due_on"] is None

    # 영문 21자도 같은 규칙으로 거절된다.
    res = loan(book_id, "a" * 21)
    assert res.status_code == 422, res.text
    assert loan_rows() == []

    # 공백 제거 후 21자이면 거절된다.
    res = loan(book_id, "  " + "나" * 21 + "  ")
    assert res.status_code == 422, res.text
    assert loan_rows() == []
    assert view_of(book_id)["status"] == "대여 가능"

    # 정확히 20자 이름은 허용되고 그대로 저장된다.
    exactly_20 = "가" * 20
    res = loan(book_id, exactly_20)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == exactly_20
    assert len(body["borrower_name"]) == 20

    rows = loan_rows()
    assert len(rows) == 1
    assert rows[0][0] == book_id
    assert rows[0][1] == exactly_20
    assert rows[0][2] is None

    listed = view_of(book_id)
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == exactly_20

    # 앞뒤 공백을 제거하면 20자인 이름도 허용되고 공백 없이 저장된다.
    book2 = add_book(client, "공백 포함 이름 검증용 책")
    res = loan(book2["id"], "   " + "다" * 20 + "   ")
    assert res.status_code == 201, res.text
    assert res.json()["borrower_name"] == "다" * 20
    assert view_of(book2["id"])["borrower_name"] == "다" * 20


def test_AC_003_11_borrower_name_required(client, db_path):
    book = add_book(client, "이름 필수 검증 책")
    url = f"/api/books/{book['id']}/loans"

    # 본문 자체가 없는 경우
    res = client.post(url)
    assert res.status_code == 422, res.text
    assert res.json()["detail"] == "이름을 입력해 주세요"

    # borrower_name이 없거나, 비었거나, 공백뿐이거나, 문자열이 아닌 경우
    invalid_bodies = [
        {},
        {"borrower_name": None},
        {"borrower_name": ""},
        {"borrower_name": "   "},
        {"borrower_name": "\t\n "},
        {"other_field": "홍길동"},
    ]
    for body in invalid_bodies:
        res = client.post(url, json=body)
        assert res.status_code == 422, (body, res.text)
        assert res.json()["detail"] == "이름을 입력해 주세요", body

    # 거절된 요청은 대여 기록을 저장하지 않고 상태도 바꾸지 않는다.
    assert _loan_count(db_path) == 0
    view = _book_view(client, book["id"])
    assert view["status"] == "대여 가능"
    assert view["borrower_name"] is None
    assert view["due_on"] is None

    # 이름을 입력하면 대여가 정상 처리된다.
    res = client.post(url, json={"borrower_name": "홍길동"})
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == "홍길동"
    assert _loan_count(db_path) == 1
    view = _book_view(client, book["id"])
    assert view["status"] == "대여 중"
    assert view["borrower_name"] == "홍길동"


def test_AC_003_12_whitespace_only_borrower_name_rejected_after_trim(client, db_path):
    book = add_book(client, "공백 이름 검증용 책")
    book_id = book["id"]

    whitespace_only_names = [
        " ",
        "     ",
        "\t",
        "\n",
        " \t \n ",
        "\u3000",
        " " * 25,
    ]

    for name in whitespace_only_names:
        res = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": name})
        assert res.status_code == 422, (repr(name), res.text)
        assert res.json()["detail"] == "이름을 입력해 주세요", repr(name)

    # 공백만 있는 이름으로는 대여 기록이 하나도 저장되지 않는다.
    assert _loan_rows(db_path) == []

    # 책은 여전히 대여 가능 상태다.
    view = _book_view(client, book_id)
    assert view["status"] == "대여 가능"
    assert view["borrower_name"] is None
    assert view["due_on"] is None

    # 경계: 앞뒤 공백을 뺀 뒤 한 글자면 통과하고, 공백을 뺀 값으로 저장된다.
    res = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "  가 \t"})
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == "가"

    rows = _loan_rows(db_path)
    assert len(rows) == 1
    assert rows[0][0] == book_id
    assert rows[0][1] == "가"
    assert rows[0][2] is None

    view = _book_view(client, book_id)
    assert view["status"] == "대여 중"
    assert view["borrower_name"] == "가"


def test_AC_003_13_borrow_save_failure_keeps_status(client, db_path, monkeypatch):
    book = add_book(client, "저장 실패 테스트 책", "저자")
    before = _book_view(client, book["id"])
    assert before["status"] == "대여 가능"
    assert _loan_rows(db_path) == []

    real_insert = rental._insert_loan

    def failing_insert(*args, **kwargs):
        # 실제로 INSERT를 실행한 뒤 저장 실패를 일으켜 롤백 여부를 확인한다.
        real_insert(*args, **kwargs)
        raise sqlite3.OperationalError("disk I/O error")

    with monkeypatch.context() as m:
        m.setattr(rental, "_insert_loan", failing_insert)
        res = _loan(client, book["id"], "홍길동")

    # 저장 실패 응답과 안내 문구
    assert res.status_code == 500
    assert res.json()["detail"] == "저장하지 못했습니다. 다시 시도해 주세요"

    # 상태를 바꾸지 않는다: 대여 기록이 남지 않고 책은 여전히 대여 가능
    assert _loan_rows(db_path) == []
    after = _book_view(client, book["id"])
    assert after["status"] == "대여 가능"
    assert after["borrower_name"] is None
    assert after["due_on"] is None
    assert after == before

    # 다시 시도하면 정상적으로 대여된다
    retry = _loan(client, book["id"], "홍길동")
    assert retry.status_code == 201
    body = retry.json()
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == "홍길동"
    rows = _loan_rows(db_path)
    assert len(rows) == 1
    assert rows[0][0] == book["id"] and rows[0][1] == "홍길동" and rows[0][2] is None
    assert _book_view(client, book["id"])["status"] == "대여 중"
