"""네트워크 없이 프론트엔드 소스에 화면 계획의 문구와 요소가 있는지 검사한다."""
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def test_AC_001_01_list_screen_shows_title_author_status():
    src = read("BookListScreen.jsx")
    assert "도서 목록" in src
    assert "book.title" in src and "book.author" in src and "book.status" in src


def test_AC_001_02_search_input_and_button():
    src = read("BookListScreen.jsx")
    assert "검색어 (책 제목)" in src
    assert ">\n          검색\n" in src or "검색</button>" in src
    assert "listBooks(" in src


def test_AC_001_03_no_result_message():
    assert "찾는 책이 없습니다" in read("BookListScreen.jsx")


def test_AC_001_04_search_sends_query_to_server_without_lowercasing_rules():
    # 대소문자 무시는 서버(SQLite LIKE)가 처리하고, 화면은 검색어를 그대로 보낸다.
    assert "q=" in read("api.js")


def test_AC_003_01_borrowed_row_shows_borrower_and_due_date():
    src = read("BookListScreen.jsx")
    assert "book.borrower_name" in src
    assert "반납 예정일" in src and "book.due_on" in src
    assert "대여" in src and "빌리는 사람 이름 (필수, 20자 이하)" in src


def test_AC_003_05_already_borrowed_message_and_AC_003_06_refetch():
    src = read("BookListScreen.jsx")
    assert "이미 대여 중인 책입니다" in src
    assert "status === 409" in src
    assert "await load(appliedQuery)" in src


def test_AC_003_08_name_required_message_and_AC_003_09_retry():
    src = read("BookListScreen.jsx")
    assert "이름을 입력해 주세요" in src
    # 이름 미입력이어도 입력값을 지우지 않는다(이름을 입력하고 다시 대여 버튼을 누른다).
    assert "setNames" in src


def test_AC_003_13_and_AC_004_04_save_failure_message():
    assert "저장하지 못했습니다. 다시 시도해 주세요" in read("api.js")
    assert "SAVE_FAILED" in read("BookListScreen.jsx")


def test_AC_004_01_and_AC_004_03_return_button_only_for_borrowed_rows():
    src = read("BookListScreen.jsx")
    assert "반납\n" in src or ">반납<" in src
    assert "returnBook(" in src
    assert "borrowed ?" in src  # 대여 중 행에만 반납, 대여 가능 행에는 대여


def test_register_button_on_list_and_app_switches_screens():
    assert "책 등록" in read("BookListScreen.jsx")
    app = read("App.jsx")
    assert "BookListScreen" in app and "BookRegisterScreen" in app


def test_AC_002_03_title_required_message():
    assert "제목을 입력해 주세요" in read("BookRegisterScreen.jsx")


def test_AC_002_04_author_kept_when_title_missing():
    src = read("BookRegisterScreen.jsx")
    assert "setAuthor('')" not in src
    assert 'setAuthor("")' not in src
    assert "value={author}" in src


def test_AC_002_05_to_07_register_fields_and_limits():
    src = read("BookRegisterScreen.jsx")
    assert "제목 (필수, 100자 이하)" in src
    assert "저자 (선택, 50자 이하)" in src
    assert "maxLength={100}" in src and "maxLength={50}" in src
    assert "등록" in src


def test_AC_002_01_and_AC_002_08_register_success_goes_to_list_and_trims():
    src = read("BookRegisterScreen.jsx")
    assert "onDone()" in src
    assert "title.trim()" in src
