"""SCR-001 도서 목록 화면과 SCR-002 도서 등록 화면의 프론트엔드 소스를 읽어 화면 동작을 검사한다."""
import re
from datetime import date, timedelta
from pathlib import Path

from conftest import add_book

from app.services import rental

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def _read(name):
    return (SRC / name).read_text(encoding="utf-8")


def _block_after(src, start_index):
    """start_index 이후 처음 나오는 '{'부터 짝이 맞는 '}'까지의 내용을 돌려준다."""
    open_idx = src.index("{", start_index)
    depth = 0
    for i in range(open_idx, len(src)):
        ch = src[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[open_idx + 1:i]
    raise AssertionError("블록의 끝을 찾지 못했습니다")


def borrowed_branch(src):
    """'borrowed ? ( ... ) : (' 사이의 대여 중 행 JSX를 돌려준다."""
    start = src.index("borrowed ? (")
    end = src.index(") : (", start)
    return src[start:end]


def available_branch(src):
    """대여 가능 행 JSX(': (' 다음부터 다음 ')}'까지)를 돌려준다."""
    start = src.index(") : (", src.index("borrowed ? ("))
    end = src.index(")}", start)
    return src[start:end]


def _extract_block(src, start_marker, end_marker):
    start = src.index(start_marker)
    end = src.index(end_marker, start + len(start_marker))
    return src[start:end]


def block_after(src, marker):
    """marker 뒤에 나오는 첫 '{'부터 짝이 맞는 '}'까지의 본문을 돌려준다."""
    start = src.index(marker)
    open_idx = src.index("{", start + len(marker) - 1)
    depth = 0
    for i in range(open_idx, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[open_idx + 1:i]
    raise AssertionError(f"블록이 닫히지 않았습니다: {marker}")


def _section(text, start_marker, end_marker):
    start = text.index(start_marker)
    end = text.index(end_marker, start + len(start_marker))
    return text[start:end]


def extract_block(src, start_marker):
    start = src.index(start_marker)
    open_idx = src.index("{", start + len(start_marker) - 1)
    depth = 0
    for i in range(open_idx, len(src)):
        ch = src[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[open_idx : i + 1]
    raise AssertionError(f"{start_marker} 블록의 끝을 찾지 못했습니다")


def test_AC_001_01_list_screen_shows_title_author_status():
    screen = read("BookListScreen.jsx")
    api = read("api.js")
    app = read("App.jsx")

    # 앱 첫 화면이 도서 목록 화면이다.
    assert "useState('list')" in app
    assert "<BookListScreen" in app
    assert "도서 목록" in screen

    # 화면을 열면 검색어 없이 전체 목록을 불러온다.
    assert re.search(r"useEffect\(\s*\(\)\s*=>\s*\{\s*load\(''\)", screen), "처음 열 때 전체 목록을 불러와야 한다"
    assert "listBooks(" in screen
    assert re.search(r"request\('GET',\s*`/api/books\$\{query\}`\)", api)
    # 검색어가 비어 있으면 q를 붙이지 않는다(전체 목록 요청).
    assert "q && q.trim()" in api

    # 서버가 돌려준 books 배열을 그대로 상태에 넣는다(잘라내거나 거르지 않는다).
    assert "setBooks(data.books)" in screen
    render_part = screen[screen.index("<ul className=\"book-list\">"):]
    assert "books.map(" in render_part
    assert "books.slice(" not in render_part
    assert "books.filter(" not in render_part

    # 책마다 한 행을 그리고, 행 안에 제목·저자·대여 상태를 표시한다.
    assert re.search(r"<li\s+key=\{book\.id\}", render_part)
    assert re.search(r"<span className=\"book-title\">\{book\.title\}</span>", render_part)
    assert re.search(r"<span className=\"book-author\">\{book\.author[^}]*\}</span>", render_part)
    assert re.search(r">\s*\{book\.status\}\s*</span>", render_part)

    # 대여 상태 값에 따라 대여 중/대여 가능을 구분해 보여 준다.
    assert "book.status === '대여 중'" in screen
    assert "badge-borrowed" in screen and "badge-available" in screen

    # 목록 불러오기 실패 시에는 실패 문구를 보여 준다(빈 목록과 구분).
    assert "setListError(LIST_FAILED)" in screen
    assert "목록을 불러오지 못했습니다. 다시 시도해 주세요" in api


def test_AC_001_03_list_screen_shows_no_result_message():
    src = read("BookListScreen.jsx")
    message = "찾는 책이 없습니다"

    # 1) 화면 소스에 안내 문구가 있다.
    assert message in src

    # 2) 문구를 상수로 두었다면 그 상수 이름을 찾고, 아니면 문구를 직접 렌더링하는지 본다.
    const_match = re.search(r"const\s+(\w+)\s*=\s*['\"]" + re.escape(message) + r"['\"]", src)
    rendered_token = "{" + const_match.group(1) + "}" if const_match else message

    # 3) 목록이 비었을 때(books.length === 0) 그 문구를 렌더링한다.
    empty_render = re.search(
        r"books\.length\s*===\s*0\s*&&\s*<[^>]+>\s*" + re.escape(rendered_token),
        src,
    )
    assert empty_render is not None, "목록이 비었을 때 안내 문구를 렌더링하는 조건이 없다"

    # 4) 첫 로딩 전이나 목록 조회 오류 때는 안내 문구를 보여 주지 않는다.
    condition_line = next(
        line for line in src.splitlines() if "books.length === 0" in line and rendered_token in line
    )
    assert "loaded" in condition_line
    assert "!listError" in condition_line

    # 5) 검색하면 서버 결과로 목록을 바꾼다(빈 배열이면 위 조건으로 안내 문구가 나타난다).
    assert "load(query)" in src
    assert "setBooks(data.books)" in src

    # 6) 화면은 검색어를 서버로 보낸다.
    api = read("api.js")
    assert "q=" in api
    assert "/api/books" in api


def test_AC_002_03_register_screen_shows_title_required_message():
    src = read("BookRegisterScreen.jsx")

    # 1) 화면에 보여 줄 문구가 정확히 정의되어 있다.
    const = re.search(r"const\s+(\w+)\s*=\s*['\"]제목을 입력해 주세요['\"]", src)
    assert const is not None, "제목 미입력 문구 '제목을 입력해 주세요'가 정의되어 있지 않다"
    msg_name = const.group(1)

    # 2) 폼 제출 시 검사 함수가 실행된다.
    assert re.search(r"<form[^>]*onSubmit=\{handleSubmit\}", src), "등록 폼이 handleSubmit에 연결되어 있지 않다"
    submit_idx = src.find("const handleSubmit")
    assert submit_idx != -1

    # 3) 제목이 비어 있으면(공백만 있어도) 오류 문구를 설정하고 등록 요청 전에 멈춘다.
    body = src[submit_idx:]
    check = re.search(r"if\s*\(\s*!\s*title\.trim\(\)\s*\)\s*\{(?P<block>.*?)\}", body, re.S)
    assert check is not None, "제목 공백 제거 후 빈 값 검사가 없다"
    block = check.group("block")
    assert re.search(r"setTitleError\(\s*" + re.escape(msg_name) + r"\s*\)", block), \
        "제목 미입력 시 '제목을 입력해 주세요'를 오류로 설정하지 않는다"
    assert re.search(r"\breturn\b", block), "제목 미입력 시 등록 요청을 막지 않는다"
    create_idx = body.find("createBook(")
    assert create_idx != -1
    assert check.start() < create_idx, "제목 검사가 등록 요청보다 먼저 실행되지 않는다"

    # 4) 설정된 오류 문구가 화면에 렌더링된다.
    render = re.search(r"\{\s*titleError\s*&&\s*\((?P<el>.*?)\)\s*\}", src, re.S)
    assert render is not None, "titleError를 화면에 표시하는 부분이 없다"
    assert "{titleError}" in render.group("el")
    assert 'role="alert"' in render.group("el")

    # 5) 서버가 422로 같은 문구를 돌려줘도 제목 오류로 표시한다.
    assert "status === 422" in src
    assert "setTitleError(err.message)" in src


def test_AC_002_04_register_screen_keeps_author_on_missing_title():
    src = _read("BookRegisterScreen.jsx")

    # 안내 문구가 정의되어 있다.
    assert re.search(r"TITLE_REQUIRED\s*=\s*['\"]제목을 입력해 주세요['\"]", src)

    # 제출 처리 함수에서 제목 미입력 검사를 찾는다.
    submit_idx = src.index("handleSubmit = async")
    submit_body = _block_after(src, src.index("=>", submit_idx))
    check = re.search(r"if\s*\(\s*!\s*title\.trim\(\)\s*\)", submit_body)
    assert check, "제목 미입력 검사가 없습니다"
    missing_block = _block_after(submit_body, check.end())

    # 제목 미입력이면 안내 문구를 띄우고 곧바로 돌아간다(등록 요청을 보내지 않는다).
    assert "setTitleError(TITLE_REQUIRED)" in missing_block
    assert re.search(r"\breturn\b", missing_block)
    assert "createBook" not in missing_block
    assert submit_body.index(check.group(0)) < submit_body.index("createBook(")

    # 제목 미입력 처리에서 저자를 지우지 않는다.
    assert "setAuthor" not in missing_block

    # 화면 전체에서 저자 상태를 바꾸는 곳은 사용자의 입력(onChange)뿐이다.
    set_author_calls = re.findall(r"setAuthor\(([^)]*\)?)\)", src)
    assert len(set_author_calls) == 1, set_author_calls
    assert "e.target.value" in set_author_calls[0]
    assert "setAuthor('')" not in src and 'setAuthor("")' not in src

    # 저자 입력란은 상태와 연결되어 있어 입력한 값이 그대로 보인다.
    assert "value={author}" in src

    # 제목 입력란이 있고 안내 문구가 화면에 표시된다.
    assert "value={title}" in src
    assert re.search(r"\{titleError\s*&&", src)
    assert re.search(r"role=\"alert\"[\s\S]*?\{titleError\}", src)


def test_AC_003_01_list_screen_shows_borrower_and_due_date(client, monkeypatch):
    list_src = read("BookListScreen.jsx")
    api_src = read("api.js")

    # 1) 화면이 대여 요청을 서버 대여 API로 보낸다.
    assert "export function borrowBook" in api_src
    assert re.search(r"request\('POST',\s*`/api/books/\$\{bookId\}/loans`", api_src)
    assert "borrower_name: borrowerName" in api_src
    assert "borrowBook(book.id, name)" in list_src

    # 2) 대여 성공 응답으로 해당 행을 새로고침 없이 바꾼다.
    handle_borrow = list_src[list_src.index("const handleBorrow"):list_src.index("const handleReturn")]
    assert "const updated = await borrowBook(" in handle_borrow
    assert "replaceBook(updated)" in handle_borrow
    assert "b.id === updated.id ? updated : b" in list_src

    # 3) 행의 대여 상태는 서버가 준 status로 판단하고 상태 문구를 그대로 보여 준다.
    assert "const borrowed = book.status === '대여 중'" in list_src
    assert "{book.status}" in list_src

    # 4) 대여 중 행에는 빌린 사람 이름과 반납 예정일이 보이고, 이름 입력란은 없다.
    borrowed_jsx = borrowed_branch(list_src)
    assert "{book.borrower_name}" in borrowed_jsx
    assert "반납 예정일 {book.due_on}" in borrowed_jsx
    assert "빌리는 사람 이름" not in borrowed_jsx

    # 대여 가능 행에는 이름 입력과 대여 버튼이 있고 빌린 사람/반납 예정일은 없다.
    available_jsx = available_branch(list_src)
    assert "빌리는 사람 이름 (필수, 20자 이하)" in available_jsx
    assert "handleBorrow(book)" in available_jsx
    assert "book.borrower_name" not in available_jsx
    assert "book.due_on" not in available_jsx

    # 5) 화면이 쓰는 필드를 서버가 실제로 돌려주는지 확인한다(대여 응답과 목록 모두).
    monkeypatch.setattr(rental, "today", lambda: date(2026, 3, 2))
    book = add_book(client, "리액트 입문", "김하나")
    res = client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "홍길동"})
    assert res.status_code == 201
    updated = res.json()
    expected_due = (date(2026, 3, 2) + timedelta(days=14)).isoformat()
    assert updated["id"] == book["id"]
    assert updated["status"] == "대여 중"
    assert updated["borrower_name"] == "홍길동"
    assert updated["due_on"] == expected_due

    listed = next(b for b in client.get("/api/books").json()["books"] if b["id"] == book["id"])
    assert listed["status"] == "대여 중"
    assert listed["borrower_name"] == "홍길동"
    assert listed["due_on"] == expected_due


def test_AC_003_05_list_screen_shows_already_rented_message():
    src = read("BookListScreen.jsx")
    api = read("api.js")

    # 1) 화면에 정확한 안내 문구가 상수로 정의되어 있다.
    m = re.search(r"const\s+ALREADY_BORROWED\s*=\s*['\"]([^'\"]+)['\"]", src)
    assert m is not None, "ALREADY_BORROWED 상수가 없습니다"
    assert m.group(1) == "이미 대여 중인 책입니다"

    # 2) 대여 처리(handleBorrow) 안에서 서버 409 응답을 받으면 해당 책 행에 이 문구를 설정한다.
    start = src.find("const handleBorrow")
    end = src.find("const handleReturn")
    assert start != -1 and end != -1 and start < end, "handleBorrow 함수를 찾을 수 없습니다"
    borrow_src = src[start:end]
    assert "borrowBook(" in borrow_src
    assert re.search(
        r"err\.status\s*===\s*409\s*\)\s*\{\s*setMessage\(\s*book\.id\s*,\s*ALREADY_BORROWED\s*\)",
        borrow_src,
    ), "409 응답 시 해당 책 행에 '이미 대여 중인 책입니다'를 설정하지 않습니다"

    # 3) 행별 메시지는 책 행 안에서 경고(role=alert)로 화면에 표시된다.
    row_start = src.find("books.map(")
    assert row_start != -1
    row_src = src[row_start:]
    assert re.search(r"\{\s*messages\[book\.id\]\s*&&", row_src)
    assert re.search(
        r'role="alert"\s*>\s*\{\s*messages\[book\.id\]\s*\}', row_src
    ), "책 행에 메시지를 표시하는 요소가 없습니다"

    # 4) API 계층이 HTTP 상태 코드를 ApiError로 넘겨 화면이 409를 구분할 수 있다.
    assert re.search(r"throw\s+new\s+ApiError\(\s*res\.status", api)
    assert "this.status = status" in api
    assert re.search(r"/api/books/\$\{bookId\}/loans", api)


def test_AC_003_06_list_screen_reloads_on_already_rented():
    src = read("BookListScreen.jsx")

    # load 함수는 서버에서 목록을 받아 화면 상태(books)를 교체해야 한다.
    load_block = _extract_block(src, "const load = useCallback", "useEffect(")
    assert "listBooks(" in load_block, "load가 목록 API를 호출하지 않는다"
    assert "setBooks(" in load_block, "load가 받아온 목록으로 화면 상태를 갱신하지 않는다"

    # 대여 처리(handleBorrow)에서 409(이미 대여 중) 분기를 찾는다.
    borrow_block = _extract_block(src, "const handleBorrow", "const handleReturn")
    assert "borrowBook(" in borrow_block, "대여 처리에서 대여 API를 호출하지 않는다"

    m = re.search(r"status\s*===\s*409", borrow_block)
    assert m is not None, "대여 처리에 409(이미 대여 중) 분기가 없다"

    branch_start = m.end()
    next_else = borrow_block.find("} else", branch_start)
    branch = borrow_block[branch_start:next_else] if next_else != -1 else borrow_block[branch_start:]

    # 409 분기 안에서 '이미 대여 중' 안내를 행에 표시한다.
    assert "ALREADY_BORROWED" in branch or "이미 대여 중인 책입니다" in branch, \
        "409 분기에서 '이미 대여 중' 메시지를 표시하지 않는다"
    assert "이미 대여 중인 책입니다" in src

    # 409 분기 안에서 목록을 다시 불러와 지금 상태를 보여 준다.
    reload_call = re.search(r"\bload\(\s*([A-Za-z_]\w*)?\s*\)", branch)
    assert reload_call is not None, "409 분기에서 목록을 다시 불러오지 않는다"
    # 현재 적용된 검색어를 유지한 채 다시 불러와야 사용자가 보던 목록의 현재 상태가 보인다.
    assert reload_call.group(1) == "appliedQuery", \
        "다시 불러올 때 현재 적용된 검색어(appliedQuery)를 사용하지 않는다"

    # 다시 불러오기 전에 분기를 빠져나가지 않아야 한다.
    reload_pos = branch.index(reload_call.group(0))
    assert "return" not in branch[:reload_pos], "목록을 다시 불러오기 전에 분기를 빠져나간다"

    # 성공 응답의 행 교체(replaceBook)로 409 상황을 덮어쓰지 않아야 한다(서버의 현재 상태로 갱신).
    assert "replaceBook(" not in branch, "409 분기에서 서버 목록 대신 로컬 행 교체를 한다"


def test_AC_003_08_list_screen_shows_name_required_message():
    src = read("BookListScreen.jsx")

    # 1) 안내 문구가 상수로 정의되어 있다.
    const_match = re.search(
        r"const\s+(\w+)\s*=\s*['\"`]이름을 입력해 주세요['\"`]", src
    )
    assert const_match, "이름 미입력 안내 문구 상수가 없습니다"
    const_name = const_match.group(1)

    # 2) 대여 처리 함수에서 공백을 제거한 이름이 비어 있으면 안내 문구를 설정하고 서버 요청 전에 멈춘다.
    start = src.find("const handleBorrow")
    assert start != -1, "handleBorrow 함수가 없습니다"
    end = src.find("const handleReturn", start)
    body = src[start:end if end != -1 else len(src)]

    assert ".trim()" in body, "이름의 앞뒤 공백을 제거하지 않습니다"
    empty_check = re.search(r"if\s*\(\s*!\s*name\s*\)", body)
    assert empty_check, "이름이 비었는지 확인하지 않습니다"

    set_msg = re.search(r"setMessage\(\s*book\.id\s*,\s*" + re.escape(const_name) + r"\s*\)", body)
    assert set_msg, "이름 미입력 시 해당 책 행에 안내 문구를 설정하지 않습니다"
    assert set_msg.start() > empty_check.start()

    borrow_call = body.find("borrowBook(")
    assert borrow_call != -1, "대여 API 호출이 없습니다"
    assert set_msg.start() < borrow_call, "안내 문구 설정이 서버 요청보다 뒤에 있습니다"
    between = body[set_msg.end():borrow_call]
    assert "return" in between, "이름 미입력인데도 대여 요청을 보냅니다"

    # 3) 설정한 메시지가 해당 책 행에 화면 문구로 표시된다.
    assert "{messages[book.id]}" in src, "책 행에 메시지를 표시하지 않습니다"
    render_idx = src.find("{messages[book.id]}")
    row_start = src.rfind('className="book-row"', 0, render_idx)
    assert row_start != -1, "메시지가 책 행 안에 표시되지 않습니다"
    assert 'role="alert"' in src[row_start:render_idx + 50]

    # 4) 서버 422 응답 문구(이름을 입력해 주세요)도 행에 그대로 보여 준다.
    assert re.search(r"status\s*===\s*422", body)
    assert "setMessage(book.id, err.message)" in body


def test_AC_003_09_name_input_and_borrow_button_remain_after_missing_name():
    src = read("BookListScreen.jsx")

    # 1) 대여 처리 함수에서 이름 미입력 분기를 찾는다.
    handle_borrow = block_after(src, "const handleBorrow = async (book) =>")
    assert "trim()" in handle_borrow
    assert "if (!name)" in handle_borrow
    missing_branch = block_after(handle_borrow, "if (!name)")

    # 2) 미입력 분기에서는 안내 문구만 그 책 행에 표시하고 곧바로 끝난다.
    assert "NAME_REQUIRED" in missing_branch
    assert "setMessage(book.id" in missing_branch
    assert "return" in missing_branch
    # 서버 요청·버튼 잠금·입력값 지우기·목록 다시 불러오기를 하지 않는다.
    assert "borrowBook(" not in missing_branch
    assert "setBusyId" not in missing_branch
    assert "setNames" not in missing_branch
    assert "load(" not in missing_branch
    assert "replaceBook" not in missing_branch
    assert "const NAME_REQUIRED = '이름을 입력해 주세요'" in src

    # 3) 미입력 분기는 서버 요청과 버튼 잠금보다 먼저 실행된다.
    assert handle_borrow.index("if (!name)") < handle_borrow.index("setBusyId(book.id)")
    assert handle_borrow.index("if (!name)") < handle_borrow.index("borrowBook(")

    # 4) 이름 입력란을 비우는 코드는 대여 성공 뒤에만 있다.
    clears = [m.start() for m in re.finditer(r"setNames\(\(prev\) => \(\{ \.\.\.prev, \[book\.id\]: ''", handle_borrow)]
    borrow_call = handle_borrow.index("await borrowBook(")
    assert all(pos > borrow_call for pos in clears)

    # 5) 대여 가능 행에는 이름 입력란과 대여 버튼이 상태와 상관없이 계속 그려진다.
    assert "borrowed ? (" in src
    available_branch = src[src.index(") : (", src.index("borrowed ? (")):]
    assert 'aria-label="빌리는 사람 이름 (필수, 20자 이하)"' in available_branch
    assert "value={names[book.id] || ''}" in available_branch
    assert "onChange={(e) => setNames((prev) => ({ ...prev, [book.id]: e.target.value }))}" in available_branch
    assert "onClick={() => handleBorrow(book)}" in available_branch
    assert re.search(r">\s*대여\s*</button>", available_branch)

    # 6) 대여 버튼은 처리 중일 때만 잠기고, 안내 문구가 있어도 잠기지 않는다.
    button_tag = re.search(r"<button[^>]*onClick=\{\(\) => handleBorrow\(book\)\}[^>]*>", available_branch)
    assert button_tag is not None
    assert "disabled={busyId === book.id}" in button_tag.group(0)
    assert "messages" not in button_tag.group(0)

    # 7) 안내 문구는 입력란을 대신하지 않고 그 행 아래에 함께 표시된다.
    assert "{messages[book.id] && (" in src
    assert src.index("{messages[book.id] && (") > src.index("onClick={() => handleBorrow(book)}")


def test_AC_003_13_list_screen_allows_retry_after_borrow_save_failure():
    src = read("BookListScreen.jsx")
    api = read("api.js")

    # api.js: 서버 500이나 네트워크 오류는 저장 실패 문구를 가진 ApiError로 바뀐다.
    assert "export const SAVE_FAILED = '저장하지 못했습니다. 다시 시도해 주세요'" in api
    assert "throw new ApiError(0, SAVE_FAILED)" in api
    assert "if (!res.ok)" in api
    assert "throw new ApiError(res.status" in api

    # 대여 처리 함수만 떼어 본다.
    handler = _section(src, "const handleBorrow", "const handleReturn")
    assert "SAVE_FAILED" in src.split("from './api.js'")[0]  # api.js에서 가져온다.

    try_block = _section(handler, "try {", "} catch (err) {")
    catch_block = _section(handler, "} catch (err) {", "} finally {")
    finally_block = handler[handler.index("} finally {"):]

    # 성공했을 때만 책 상태를 바꾸고 이름 입력을 비운다(서버 응답 이후).
    assert "await borrowBook(book.id, name)" in try_block
    assert try_block.index("await borrowBook(") < try_block.index("replaceBook(updated)")
    assert "setNames(" in try_block

    # 저장 실패(그 밖의 오류) 분기: 해당 책 행에 저장 실패 문구를 보여 준다.
    else_branch = catch_block[catch_block.rindex("} else {"):]
    assert "setMessage(book.id, SAVE_FAILED)" in else_branch

    # 실패해도 화면의 책 상태를 바꾸지 않고, 입력한 이름도 지우지 않는다.
    assert "replaceBook(" not in catch_block
    assert "setBooks(" not in catch_block
    assert "setNames(" not in catch_block
    assert "load(" not in else_branch  # 저장 실패는 목록을 다시 불러오지 않는다.

    # 자동 재시도는 하지 않는다(실패 분기에서 다시 borrowBook을 부르지 않는다).
    assert "borrowBook(" not in catch_block
    assert "setTimeout" not in handler

    # 처리 후 버튼 잠금을 풀어 사용자가 대여 버튼을 다시 누를 수 있다.
    assert "setBusyId(null)" in finally_block
    assert "disabled={busyId === book.id} onClick={() => handleBorrow(book)}" in src

    # 대여 가능한 행의 이름 입력값은 상태(names)에 묶여 있어 실패 후에도 유지된다.
    assert "value={names[book.id] || ''}" in src

    # 행별 오류 문구가 해당 책 행에 표시된다.
    assert "messages[book.id] &&" in src
    assert "{messages[book.id]}" in src


def test_AC_004_04_list_screen_allows_retry_after_return_save_failure():
    api = read("api.js")
    # 저장 실패 문구가 서버 문구와 같다.
    assert "export const SAVE_FAILED = '저장하지 못했습니다. 다시 시도해 주세요'" in api
    # 500 등 실패 응답은 예외(ApiError)로 던져 화면이 성공으로 처리하지 않는다.
    assert "if (!res.ok)" in api
    assert "throw new ApiError(res.status" in api

    src = read("BookListScreen.jsx")
    assert "SAVE_FAILED" in src

    body = extract_block(src, "const handleReturn = async (book) => {")
    assert "try {" in body and "} catch (err) {" in body and "} finally {" in body

    try_part, rest = body.split("} catch (err) {", 1)
    catch_part, finally_part = rest.split("} finally {", 1)

    # 성공했을 때만 행 상태를 바꾼다.
    assert "returnBook(book.id)" in try_part
    assert "replaceBook(updated)" in try_part
    assert try_part.index("returnBook(book.id)") < try_part.index("replaceBook(updated)")

    # 실패 처리에서는 상태(책 목록)를 바꾸지 않는다.
    assert "replaceBook" not in catch_part
    assert "setBooks" not in catch_part
    # 저장 실패(그 밖의 오류)는 해당 행에 저장 실패 문구를 보여 준다.
    assert re.search(r"else\s*\{\s*setMessage\(book\.id,\s*SAVE_FAILED\)", catch_part)

    # 실패 후에도 버튼 잠금을 풀어 다시 시도할 수 있다.
    assert "setBusyId(null)" in finally_part

    # 대여 중 행의 반납 버튼은 처리 중일 때만 비활성이며 다시 handleReturn을 호출한다.
    assert re.search(
        r"<button[^>]*disabled=\{busyId === book\.id\}[^>]*onClick=\{\(\) => handleReturn\(book\)\}[^>]*>\s*반납\s*</button>",
        src,
    )
    # 오류 문구는 해당 책 행에 표시한다.
    assert "messages[book.id]" in src
