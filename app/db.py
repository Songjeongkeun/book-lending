"""SQLite 연결, 스키마, 트랜잭션 헬퍼."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# DB 파일 경로는 환경 변수 BOOKS_DB_PATH로 바꿀 수 있다(기본값 있음).
DEFAULT_DB_PATH = "data/books.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    borrower_name TEXT NOT NULL,
    borrowed_on TEXT NOT NULL,
    due_on TEXT NOT NULL,
    returned_on TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_loans_open_book
    ON loans(book_id) WHERE returned_on IS NULL;
"""

# 대여 상태는 컬럼으로 저장하지 않고 미반납 대여 기록 유무로 계산한다.
BOOK_VIEW_SQL = (
    "SELECT b.id, b.title, b.author, l.borrower_name, l.borrowed_on, l.due_on "
    "FROM books b LEFT JOIN loans l ON l.book_id = b.id AND l.returned_on IS NULL"
)


def get_db_path() -> str:
    return os.environ.get("BOOKS_DB_PATH", DEFAULT_DB_PATH)


def connect() -> sqlite3.Connection:
    path = get_db_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    # isolation_level=None: 트랜잭션은 transaction()에서 직접 BEGIN/COMMIT 한다.
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
    finally:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection):
    """한 트랜잭션. 예외가 나면 롤백해 상태를 바꾸지 않는다."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def row_to_view(row: sqlite3.Row, include_borrowed_on: bool = False) -> dict:
    borrowed = row["borrower_name"] is not None
    view = {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "status": "대여 중" if borrowed else "대여 가능",
        "borrower_name": row["borrower_name"] if borrowed else None,
        "due_on": row["due_on"] if borrowed else None,
    }
    if include_borrowed_on:
        view["borrowed_on"] = row["borrowed_on"] if borrowed else None
    return view


def fetch_book_view(conn: sqlite3.Connection, book_id: int, include_borrowed_on: bool = False):
    row = conn.execute(BOOK_VIEW_SQL + " WHERE b.id = ?", (book_id,)).fetchone()
    if row is None:
        return None
    return row_to_view(row, include_borrowed_on)
