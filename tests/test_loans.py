import sqlite3
from datetime import date

from conftest import add_book

from app.services import rental


def loan(client, book_id, name="홍길동"):
    return client.post(f"/api/books/{book_id}/loans", json={"borrower_name": name})


def loan_rows(db_path):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT book_id, borrower_name, returned_on FROM loans").fetchall()
    finally:
        conn.close()


def status_of(client, book_id):
    return next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)


def test_AC_003_01_borrow_changes_status_and_shows_borrower_and_due(client):
    book = add_book(client, "책")
    res = loan(client, book["id"], "홍길동")
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "대여 중"
    assert body["borrower_name"] == "홍길동"
    assert body["due_on"]
    listed = status_of(client, book["id"])
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "홍길동"
    assert listed["due_on"] == body["due_on"]


def test_AC_003_02_due_date_is_14_days_after_borrowed_day(client, monkeypatch):
    monkeypatch.setattr(rental, "today", lambda: date(2026, 12, 20))
    book = add_book(client, "책")
    body = loan(client, book["id"]).json()
    assert body["borrowed_on"] == "2026-12-20"
    assert body["due_on"] == "2027-01-03"


def test_AC_003_03_cannot_borrow_already_borrowed_book(client):
    book = add_book(client, "책")
    assert loan(client, book["id"], "갑").status_code == 201
    res = loan(client, book["id"], "을")
    assert res.status_code == 409
    assert status_of(client, book["id"])["borrower_name"] == "갑"


def test_AC_003_04_rejected_borrow_saves_no_record(client, db_path):
    book = add_book(client, "책")
    loan(client, book["id"], "갑")
    loan(client, book["id"], "을")
    rows = loan_rows(db_path)
    assert len(rows) == 1 and rows[0][1] == "갑"


def test_AC_003_04_concurrent_duplicate_blocked_by_unique_index(client, db_path, monkeypatch):
    book = add_book(client, "책")
    loan(client, book["id"], "갑")
    # 동시 요청 흉내: 사전 확인이 놓쳐도 부분 유일 인덱스가 막아 409가 된다.
    monkeypatch.setattr(rental, "_find_open_loan", lambda conn, book_id: None)
    res = loan(client, book["id"], "을")
    assert res.status_code == 409
    assert res.json()["detail"] == "이미 대여 중인 책입니다"
    assert len(loan_rows(db_path)) == 1


def test_AC_003_05_already_borrowed_message(client):
    book = add_book(client, "책")
    loan(client, book["id"])
    res = loan(client, book["id"], "다른사람")
    assert res.status_code == 409
    assert res.json()["detail"] == "이미 대여 중인 책입니다"


def test_AC_003_06_list_refetch_shows_current_state_after_conflict(client):
    book = add_book(client, "책")
    loan(client, book["id"], "갑")
    assert loan(client, book["id"], "을").status_code == 409
    current = status_of(client, book["id"])
    assert current["status"] == "대여 중"
    assert current["borrower_name"] == "갑"


def test_AC_003_07_missing_name_saves_nothing(client, db_path):
    book = add_book(client, "책")
    for body in ({}, {"borrower_name": ""}, {"borrower_name": "   "}, {"borrower_name": None}):
        res = client.post(f"/api/books/{book['id']}/loans", json=body)
        assert res.status_code == 422
    assert loan_rows(db_path) == []
    assert status_of(client, book["id"])["status"] == "대여 가능"


def test_AC_003_08_missing_name_message(client):
    book = add_book(client, "책")
    res = loan(client, book["id"], "  ")
    assert res.status_code == 422
    assert res.json()["detail"] == "이름을 입력해 주세요"


def test_AC_003_09_can_retry_after_name_error(client):
    book = add_book(client, "책")
    assert loan(client, book["id"], "").status_code == 422
    assert loan(client, book["id"], "홍길동").status_code == 201


def test_AC_003_10_name_max_20(client):
    book = add_book(client, "책")
    res = loan(client, book["id"], "가" * 21)
    assert res.status_code == 422
    assert res.json()["detail"] == "이름은 20자 이하로 입력해 주세요"
    assert status_of(client, book["id"])["status"] == "대여 가능"
    assert loan(client, book["id"], "가" * 20).status_code == 201


def test_AC_003_11_name_is_required(client):
    book = add_book(client, "책")
    res = client.post(f"/api/books/{book['id']}/loans")
    assert res.status_code == 422


def test_AC_003_12_name_is_trimmed(client):
    book = add_book(client, "책")
    res = loan(client, book["id"], "  홍길동  ")
    assert res.status_code == 201
    assert res.json()["borrower_name"] == "홍길동"
    book2 = add_book(client, "책2")
    assert loan(client, book2["id"], " " + "가" * 20 + " ").status_code == 201
    book3 = add_book(client, "책3")
    assert loan(client, book3["id"], " " + "가" * 21 + " ").status_code == 422


def test_AC_003_13_save_failure_rolls_back_and_can_retry(client, db_path, monkeypatch):
    book = add_book(client, "책")
    real = rental._insert_loan

    def failing(*args, **kwargs):
        real(*args, **kwargs)
        raise sqlite3.OperationalError("disk I/O error")

    with monkeypatch.context() as m:
        m.setattr(rental, "_insert_loan", failing)
        res = loan(client, book["id"])
    assert res.status_code == 500
    assert res.json()["detail"] == "저장하지 못했습니다. 다시 시도해 주세요"
    assert loan_rows(db_path) == []
    assert status_of(client, book["id"])["status"] == "대여 가능"
    # 다시 시도하면 성공
    assert loan(client, book["id"]).status_code == 201


def test_borrow_unknown_book_404(client):
    res = loan(client, 9999)
    assert res.status_code == 404
    assert res.json()["detail"] == "책을 찾을 수 없습니다"
