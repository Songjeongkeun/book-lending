import sqlite3

from conftest import add_book

from app.services import rental


def loan(client, book_id, name="홍길동"):
    return client.post(f"/api/books/{book_id}/loans", json={"borrower_name": name})


def give_back(client, book_id):
    return client.post(f"/api/books/{book_id}/return")


def status_of(client, book_id):
    return next(b for b in client.get("/api/books").json()["books"] if b["id"] == book_id)


def loan_rows(db_path):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT borrower_name, returned_on FROM loans ORDER BY id").fetchall()
    finally:
        conn.close()


def test_AC_004_01_return_makes_book_available(client, db_path):
    book = add_book(client, "책")
    loan(client, book["id"])
    res = give_back(client, book["id"])
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "대여 가능"
    assert body["borrower_name"] is None and body["due_on"] is None
    assert status_of(client, book["id"])["status"] == "대여 가능"
    # 반납한 대여 기록은 지우지 않고 반납일과 함께 남는다.
    rows = loan_rows(db_path)
    assert len(rows) == 1 and rows[0][0] == "홍길동" and rows[0][1] is not None


def test_AC_004_02_returned_book_can_be_borrowed_again(client, db_path):
    book = add_book(client, "책")
    loan(client, book["id"], "갑")
    give_back(client, book["id"])
    res = loan(client, book["id"], "을")
    assert res.status_code == 201
    assert status_of(client, book["id"])["borrower_name"] == "을"
    rows = loan_rows(db_path)
    assert [r[0] for r in rows] == ["갑", "을"]
    assert rows[0][1] is not None and rows[1][1] is None


def test_AC_004_03_available_book_cannot_be_returned(client):
    book = add_book(client, "책")
    res = give_back(client, book["id"])
    assert res.status_code == 409
    assert res.json()["detail"] == "대여 중인 책이 아닙니다"
    assert status_of(client, book["id"])["status"] == "대여 가능"


def test_AC_004_03_second_return_is_rejected_and_keeps_return_date(client, db_path):
    book = add_book(client, "책")
    loan(client, book["id"])
    assert give_back(client, book["id"]).status_code == 200
    first = loan_rows(db_path)
    assert give_back(client, book["id"]).status_code == 409
    assert loan_rows(db_path) == first


def test_return_unknown_book_404(client):
    res = give_back(client, 9999)
    assert res.status_code == 404
    assert res.json()["detail"] == "책을 찾을 수 없습니다"


def test_AC_004_04_save_failure_rolls_back_and_keeps_loan(client, db_path, monkeypatch):
    book = add_book(client, "책")
    loan(client, book["id"])
    real = rental._mark_returned

    def failing(*args, **kwargs):
        real(*args, **kwargs)
        raise sqlite3.OperationalError("disk I/O error")

    with monkeypatch.context() as m:
        m.setattr(rental, "_mark_returned", failing)
        res = give_back(client, book["id"])
    assert res.status_code == 500
    assert res.json()["detail"] == "저장하지 못했습니다. 다시 시도해 주세요"
    assert status_of(client, book["id"])["status"] == "대여 중"
    assert loan_rows(db_path)[0][1] is None
    # 다시 시도하면 성공
    assert give_back(client, book["id"]).status_code == 200
