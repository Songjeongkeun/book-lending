from conftest import add_book


def titles(res):
    return [b["title"] for b in res.json()["books"]]


def test_AC_001_01_list_shows_all_books_with_title_author_status(client):
    add_book(client, "파이썬 입문", "김철수")
    add_book(client, "자바 기초")
    res = client.get("/api/books")
    assert res.status_code == 200
    books = res.json()["books"]
    assert len(books) == 2
    assert books[0]["title"] == "파이썬 입문"
    assert books[0]["author"] == "김철수"
    assert books[0]["status"] == "대여 가능"
    assert books[1]["title"] == "자바 기초"
    assert books[1]["author"] is None
    assert books[1]["borrower_name"] is None and books[1]["due_on"] is None


def test_AC_001_01_list_shows_borrower_for_loaned_book(client):
    book = add_book(client, "대여될 책")
    client.post(f"/api/books/{book['id']}/loans", json={"borrower_name": "홍길동"})
    b = client.get("/api/books").json()["books"][0]
    assert b["status"] == "대여 중"
    assert b["borrower_name"] == "홍길동"
    assert b["due_on"]


def test_AC_001_02_search_returns_only_title_matches(client):
    add_book(client, "파이썬 입문", "김철수")
    add_book(client, "자바 기초", "파이썬")  # 저자에만 들어 있으면 제외
    add_book(client, "고급 파이썬")
    res = client.get("/api/books", params={"q": "파이썬"})
    assert titles(res) == ["파이썬 입문", "고급 파이썬"]


def test_AC_001_02_empty_query_returns_all(client):
    add_book(client, "A")
    add_book(client, "B")
    assert len(client.get("/api/books", params={"q": ""}).json()["books"]) == 2


def test_AC_001_03_no_match_returns_empty_list(client):
    add_book(client, "파이썬 입문")
    res = client.get("/api/books", params={"q": "없는책"})
    assert res.status_code == 200
    assert res.json() == {"books": []}


def test_AC_001_04_search_is_case_insensitive(client):
    add_book(client, "Python Basics")
    assert titles(client.get("/api/books", params={"q": "pYTHON"})) == ["Python Basics"]
    assert titles(client.get("/api/books", params={"q": "BASICS"})) == ["Python Basics"]


def test_AC_001_02_like_wildcards_are_escaped(client):
    add_book(client, "100% 완벽")
    add_book(client, "100 완벽")
    add_book(client, "a_b")
    add_book(client, "axb")
    assert titles(client.get("/api/books", params={"q": "%"})) == ["100% 완벽"]
    assert titles(client.get("/api/books", params={"q": "_"})) == ["a_b"]
