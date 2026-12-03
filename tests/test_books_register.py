from conftest import add_book


def count(client):
    return len(client.get("/api/books").json()["books"])


def test_AC_002_01_register_shows_in_list_as_available(client):
    res = client.post("/api/books", json={"title": "파이썬 입문", "author": "김철수"})
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "대여 가능"
    assert body["borrower_name"] is None and body["due_on"] is None
    listed = client.get("/api/books").json()["books"]
    assert listed[0]["title"] == "파이썬 입문"
    assert listed[0]["author"] == "김철수"
    assert listed[0]["status"] == "대여 가능"


def test_AC_002_02_empty_title_is_not_registered(client):
    for body in ({"title": ""}, {"title": "   "}, {"author": "저자"}, {"title": None}):
        res = client.post("/api/books", json=body)
        assert res.status_code == 422
    assert count(client) == 0


def test_AC_002_03_empty_title_message(client):
    res = client.post("/api/books", json={"title": "  ", "author": "저자"})
    assert res.status_code == 422
    assert res.json()["detail"] == "제목을 입력해 주세요"


def test_AC_002_04_empty_title_rejected_without_saving_author(client):
    # 서버는 아무것도 저장하지 않는다. 저자 유지는 화면(test_frontend_sources)에서 검사한다.
    res = client.post("/api/books", json={"title": "", "author": "김철수"})
    assert res.status_code == 422
    assert count(client) == 0


def test_AC_002_05_title_max_100(client):
    assert client.post("/api/books", json={"title": "가" * 100}).status_code == 201
    res = client.post("/api/books", json={"title": "가" * 101})
    assert res.status_code == 422
    assert res.json()["detail"] == "제목은 100자 이하로 입력해 주세요"
    assert count(client) == 1


def test_AC_002_06_author_max_50(client):
    assert client.post("/api/books", json={"title": "t", "author": "a" * 50}).status_code == 201
    res = client.post("/api/books", json={"title": "t2", "author": "a" * 51})
    assert res.status_code == 422
    assert res.json()["detail"] == "저자는 50자 이하로 입력해 주세요"
    assert count(client) == 1


def test_AC_002_07_author_is_optional(client):
    for body in ({"title": "a"}, {"title": "b", "author": None}, {"title": "c", "author": ""}):
        res = client.post("/api/books", json=body)
        assert res.status_code == 201
        assert res.json()["author"] is None
    assert count(client) == 3


def test_AC_002_08_title_is_trimmed(client):
    res = client.post("/api/books", json={"title": "   제목  "})
    assert res.status_code == 201
    assert res.json()["title"] == "제목"
    # 앞뒤 공백을 빼고 100자이면 통과, 공백 제거 후 101자이면 거절
    assert client.post("/api/books", json={"title": " " + "가" * 100 + " "}).status_code == 201
    assert client.post("/api/books", json={"title": " " + "가" * 101 + " "}).status_code == 422


def test_AC_002_01_duplicate_titles_allowed(client):
    add_book(client, "같은 책", "같은 저자")
    add_book(client, "같은 책", "같은 저자")
    assert count(client) == 2
