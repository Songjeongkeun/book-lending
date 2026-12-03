"""/api/books 엔드포인트: 목록·검색, 등록, 대여, 반납."""
import sqlite3
from contextlib import closing
from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Body, HTTPException

from app import schemas
from app.db import BOOK_VIEW_SQL, connect, fetch_book_view, row_to_view, transaction
from app.services import rental

router = APIRouter(prefix="/api/books")


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("")
def list_books(q: Optional[str] = None):
    try:
        with closing(connect()) as conn:
            sql = BOOK_VIEW_SQL
            params: list = []
            if q and q.strip():
                # LIKE는 영문 대소문자를 구분하지 않는다. %와 _는 이스케이프한다.
                sql += " WHERE b.title LIKE ? ESCAPE '\\'"
                params.append("%" + _escape_like(q.strip()) + "%")
            sql += " ORDER BY b.id"
            rows = conn.execute(sql, params).fetchall()
        return {"books": [row_to_view(r) for r in rows]}
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail=schemas.MSG_LIST_FAILED)


@router.post("", status_code=201)
def create_book(payload: Any = Body(default=None)):
    title, author = schemas.validate_book_input(payload)
    try:
        with closing(connect()) as conn:
            with transaction(conn):
                cur = conn.execute(
                    "INSERT INTO books (title, author, created_at) VALUES (?, ?, ?)",
                    (title, author, datetime.now().isoformat(timespec="seconds")),
                )
                return fetch_book_view(conn, cur.lastrowid)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail=schemas.MSG_SAVE_FAILED)


@router.post("/{book_id}/loans", status_code=201)
def borrow_book(book_id: int, payload: Any = Body(default=None)):
    name = schemas.validate_borrower_name(payload)
    try:
        with closing(connect()) as conn:
            return rental.borrow(conn, book_id, name)
    except rental.BookNotFound:
        raise HTTPException(status_code=404, detail=schemas.MSG_BOOK_NOT_FOUND)
    except rental.AlreadyBorrowed:
        raise HTTPException(status_code=409, detail=schemas.MSG_ALREADY_BORROWED)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail=schemas.MSG_SAVE_FAILED)


@router.post("/{book_id}/return")
def return_book(book_id: int):
    try:
        with closing(connect()) as conn:
            return rental.give_back(conn, book_id)
    except rental.BookNotFound:
        raise HTTPException(status_code=404, detail=schemas.MSG_BOOK_NOT_FOUND)
    except rental.NotBorrowed:
        raise HTTPException(status_code=409, detail=schemas.MSG_NOT_BORROWED)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail=schemas.MSG_SAVE_FAILED)
