import sqlite3

from conftest import add_book

from app.services import rental


def _status_of(client, book_id):
    books = client.get("/api/books").json()["books"]
    return next(b for b in books if b["id"] == book_id)


def _loan_rows(db_path):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            "SELECT book_id, borrower_name, borrowed_on, due_on, returned_on FROM loans ORDER BY id"
        ).fetchall()
    finally:
        conn.close()


def _book_in_list(client, book_id):
    res = client.get("/api/books")
    assert res.status_code == 200
    return next(b for b in res.json()["books"] if b["id"] == book_id)


def test_AC_004_01_return_sets_status_available(client, db_path):
    book = add_book(client, "반납 테스트 책", "김철수")
    book_id = book["id"]

    borrow_res = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "홍길동"})
    assert borrow_res.status_code == 201, borrow_res.text
    assert borrow_res.json()["status"] == "대여 중"
    before = _status_of(client, book_id)
    assert before["status"] == "대여 중"
    assert before["borrower_name"] == "홍길동"

    res = client.post(f"/api/books/{book_id}/return")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["id"] == book_id
    assert body["title"] == "반납 테스트 책"
    assert body["author"] == "김철수"
    assert body["status"] == "대여 가능"
    assert body["borrower_name"] is None
    assert body["due_on"] is None

    after = _status_of(client, book_id)
    assert after["status"] == "대여 가능"
    assert after["borrower_name"] is None
    assert after["due_on"] is None

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT borrower_name, returned_on FROM loans WHERE book_id = ?", (book_id,)
        ).fetchall()
    finally:
        conn.close()
    assert len(rows) == 1
    assert rows[0][0] == "홍길동"
    assert rows[0][1] is not None

    again = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "이영희"})
    assert again.status_code == 201, again.text
    assert again.json()["status"] == "대여 중"


def test_AC_004_02_returned_book_can_be_borrowed_by_another_person(client, db_path):
    book = add_book(client, "반납 후 재대여 책", "저자")
    book_id = book["id"]

    first = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "김하나"})
    assert first.status_code == 201, first.text
    assert first.json()["status"] == "대여 중"
    assert first.json()["borrower_name"] == "김하나"

    returned = client.post(f"/api/books/{book_id}/return")
    assert returned.status_code == 200, returned.text
    assert returned.json()["status"] == "대여 가능"
    assert returned.json()["borrower_name"] is None
    assert returned.json()["due_on"] is None

    second = client.post(f"/api/books/{book_id}/loans", json={"borrower_name": "이두리"})
    assert second.status_code == 201, second.text
    body = second.json()
    assert body["id"] == book_id
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == "이두리"
    assert body["due_on"]

    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "이두리"
    assert listed["due_on"] == body["due_on"]

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT borrower_name, returned_on FROM loans WHERE book_id = ? ORDER BY id",
            (book_id,),
        ).fetchall()
    finally:
        conn.close()
    assert [r[0] for r in rows] == ["김하나", "이두리"]
    assert rows[0][1] is not None
    assert rows[1][1] is None


def test_AC_004_03_cannot_return_available_book(client, db_path):
    # 1) 등록만 하고 한 번도 빌리지 않은 책(대여 가능)
    book = add_book(client, "반납 불가 테스트 책", "저자")
    assert book["status"] == "대여 가능"
    rows_before = _loan_rows(db_path)
    assert rows_before == []

    res = client.post(f"/api/books/{book['id']}/return")

    assert res.status_code == 409
    assert res.json()["detail"] == "대여 중인 책이 아닙니다"
    # 상태 변경 없음: 여전히 대여 가능, 빌린 사람/반납 예정일 없음
    listed = _book_in_list(client, book["id"])
    assert listed["status"] == "대여 가능"
    assert listed["borrower_name"] is None
    assert listed["due_on"] is None
    # 대여 기록이 새로 생기거나 바뀌지 않음
    assert _loan_rows(db_path) == rows_before

    # 2) 대여 후 반납되어 다시 대여 가능해진 책
    other = add_book(client, "반납 완료된 책")
    borrow = client.post(f"/api/books/{other['id']}/loans", json={"borrower_name": "홍길동"})
    assert borrow.status_code == 201
    first_return = client.post(f"/api/books/{other['id']}/return")
    assert first_return.status_code == 200
    assert first_return.json()["status"] == "대여 가능"
    rows_after_first_return = _loan_rows(db_path)
    assert len(rows_after_first_return) == 1
    assert rows_after_first_return[0][4] is not None

    res2 = client.post(f"/api/books/{other['id']}/return")

    assert res2.status_code == 409
    assert res2.json()["detail"] == "대여 중인 책이 아닙니다"
    listed2 = _book_in_list(client, other["id"])
    assert listed2["status"] == "대여 가능"
    assert listed2["borrower_name"] is None
    assert listed2["due_on"] is None
    # 기존 반납일을 덮어쓰지 않고 기록도 늘어나지 않음
    assert _loan_rows(db_path) == rows_after_first_return

    # 다른 책(첫 번째 책)의 상태에도 영향 없음
    assert _book_in_list(client, book["id"])["status"] == "대여 가능"


def test_AC_004_04_return_save_failure_keeps_rented_status(client, db_path, monkeypatch):
    book = add_book(client, "반납 실패 테스트 책")
    res = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "홍길동"})
    assert res.status_code == 201
    borrowed = res.json()
    due_on = borrowed["due_on"]

    real_mark_returned = rental._mark_returned

    def failing_mark_returned(*args, **kwargs):
        # 반납일 갱신을 실제로 수행한 뒤 저장 오류를 일으켜 롤백 여부를 확인한다.
        real_mark_returned(*args, **kwargs)
        raise sqlite3.OperationalError("disk I/O error")

    with monkeypatch.context() as m:
        m.setattr(rental, "_mark_returned", failing_mark_returned)
        failed = client.post(f"/api/books/{book['id']}/return")

    # 저장 실패 응답과 다시 시도 안내 문구
    assert failed.status_code == 500
    assert failed.json()["detail"] == "저장하지 못했습니다. 다시 시도해 주세요"

    # 상태가 바뀌지 않았다: 여전히 대여 중이고 빌린 사람과 반납 예정일이 그대로다.
    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "홍길동"
    assert listed["due_on"] == due_on

    # DB에도 반납일이 기록되지 않았다(롤백).
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT borrower_name, returned_on FROM loans WHERE book_id = ? ORDER BY id",
            (book["id"],),
        ).fetchall()
    finally:
        conn.close()
    assert len(rows) == 1
    assert rows[0][0] == "홍길동"
    assert rows[0][1] is None

    # 다시 시도하면 반납에 성공한다.
    retry = client.post(f"/api/books/{book['id']}/return")
    assert retry.status_code == 200
    body = retry.json()
    assert body["status"] == "대여 가능"
    assert body["borrower_name"] is None and body["due_on"] is None

    after = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
    assert after["status"] == "대여 가능"

    conn = sqlite3.connect(db_path)
    try:
        rows_after = conn.execute(
            "SELECT borrower_name, returned_on FROM loans WHERE book_id = ? ORDER BY id",
            (book["id"],),
        ).fetchall()
    finally:
        conn.close()
    assert len(rows_after) == 1
    assert rows_after[0][1] is not None
