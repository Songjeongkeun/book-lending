"""RentalService: 대여·반납을 한 트랜잭션으로 처리한다."""
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.db import fetch_book_view, transaction

LOAN_DAYS = 14


class RentalError(Exception):
    pass


class BookNotFound(RentalError):
    pass


class AlreadyBorrowed(RentalError):
    pass


class NotBorrowed(RentalError):
    pass


def today() -> date:
    """대여일 기준 날짜. 기본은 한국 시간(Asia/Seoul).
    TODO(결정 필요): 시간대 기준이 확정되지 않았다. 환경 변수 APP_TIMEZONE으로 바꿀 수 있다."""
    name = os.environ.get("APP_TIMEZONE", "Asia/Seoul")
    try:
        tz = ZoneInfo(name)
    except Exception:
        tz = timezone(timedelta(hours=9))
    return datetime.now(tz).date()


def _book_exists(conn: sqlite3.Connection, book_id: int) -> bool:
    return conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is not None


def _find_open_loan(conn: sqlite3.Connection, book_id: int):
    return conn.execute(
        "SELECT id FROM loans WHERE book_id = ? AND returned_on IS NULL", (book_id,)
    ).fetchone()


def _insert_loan(conn, book_id: int, borrower_name: str, borrowed_on: date, due_on: date) -> None:
    conn.execute(
        "INSERT INTO loans (book_id, borrower_name, borrowed_on, due_on) VALUES (?, ?, ?, ?)",
        (book_id, borrower_name, borrowed_on.isoformat(), due_on.isoformat()),
    )


def _mark_returned(conn, loan_id: int, returned_on: date) -> None:
    conn.execute(
        "UPDATE loans SET returned_on = ? WHERE id = ? AND returned_on IS NULL",
        (returned_on.isoformat(), loan_id),
    )


def borrow(conn: sqlite3.Connection, book_id: int, borrower_name: str) -> dict:
    """대여 가능한 책에 대여 기록을 만든다. 실패하면 롤백한다."""
    with transaction(conn):
        if not _book_exists(conn, book_id):
            raise BookNotFound()
        if _find_open_loan(conn, book_id) is not None:
            raise AlreadyBorrowed()
        borrowed_on = today()
        due_on = borrowed_on + timedelta(days=LOAN_DAYS)
        try:
            _insert_loan(conn, book_id, borrower_name, borrowed_on, due_on)
        except sqlite3.IntegrityError as exc:
            # 동시 요청으로 부분 유일 인덱스를 위반한 경우도 이미 대여 중이다.
            raise AlreadyBorrowed() from exc
        return fetch_book_view(conn, book_id, include_borrowed_on=True)


def give_back(conn: sqlite3.Connection, book_id: int) -> dict:
    """대여 중인 책의 미반납 기록에 반납일을 기록한다(기록은 삭제하지 않는다)."""
    with transaction(conn):
        if not _book_exists(conn, book_id):
            raise BookNotFound()
        loan = _find_open_loan(conn, book_id)
        if loan is None:
            raise NotBorrowed()
        _mark_returned(conn, loan["id"], today())
        return fetch_book_view(conn, book_id)
