"""요청 본문 검증(공백 제거와 길이 제한)과 오류 문구."""
from typing import Any, Optional, Tuple

from fastapi import HTTPException

TITLE_MAX = 100
AUTHOR_MAX = 50
NAME_MAX = 20

MSG_TITLE_REQUIRED = "제목을 입력해 주세요"
# TODO(결정 필요): 아래 세 초과 안내 문구는 기획서에 없어 제안값이다. 확정되면 바꾼다.
MSG_TITLE_TOO_LONG = "제목은 100자 이하로 입력해 주세요"
MSG_AUTHOR_TOO_LONG = "저자는 50자 이하로 입력해 주세요"
MSG_NAME_TOO_LONG = "이름은 20자 이하로 입력해 주세요"
# TODO(결정 필요): 반납 불가 문구도 제안값이다.
MSG_NOT_BORROWED = "대여 중인 책이 아닙니다"

MSG_NAME_REQUIRED = "이름을 입력해 주세요"
MSG_ALREADY_BORROWED = "이미 대여 중인 책입니다"
MSG_BOOK_NOT_FOUND = "책을 찾을 수 없습니다"
MSG_SAVE_FAILED = "저장하지 못했습니다. 다시 시도해 주세요"
MSG_LIST_FAILED = "목록을 불러오지 못했습니다. 다시 시도해 주세요"


def _fail(status: int, message: str):
    raise HTTPException(status_code=status, detail=message)


def _as_dict(payload: Any) -> dict:
    return payload if isinstance(payload, dict) else {}


def validate_book_input(payload: Any) -> Tuple[str, Optional[str]]:
    """제목(공백 제거 후 1~100자)과 저자(선택, 50자 이하)를 검증해 (title, author)를 돌려준다."""
    data = _as_dict(payload)
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        _fail(422, MSG_TITLE_REQUIRED)
    title = title.strip()
    if len(title) > TITLE_MAX:
        _fail(422, MSG_TITLE_TOO_LONG)

    author = data.get("author")
    if author is None:
        return title, None
    if not isinstance(author, str):
        _fail(422, MSG_AUTHOR_TOO_LONG)
    author = author.strip()
    if len(author) > AUTHOR_MAX:
        _fail(422, MSG_AUTHOR_TOO_LONG)
    return title, (author or None)


def validate_borrower_name(payload: Any) -> str:
    """빌리는 사람 이름(필수, 공백 제거 후 1~20자)을 검증한다."""
    data = _as_dict(payload)
    name = data.get("borrower_name")
    if not isinstance(name, str) or not name.strip():
        _fail(422, MSG_NAME_REQUIRED)
    name = name.strip()
    if len(name) > NAME_MAX:
        _fail(422, MSG_NAME_TOO_LONG)
    return name
