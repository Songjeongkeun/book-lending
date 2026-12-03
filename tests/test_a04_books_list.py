from conftest import add_book


def _titles(res):
    assert res.status_code == 200, res.text
    return [b["title"] for b in res.json()["books"]]


def test_AC_001_01_list_all_books_with_title_author_status(client):
    registered = [
        add_book(client, "파이썬 입문", "김철수"),
        add_book(client, "자바 기초"),
        add_book(client, "Clean Code", "Robert C. Martin"),
    ]
    borrowed_id = registered[2]["id"]
    loan_res = client.post(
        f"/api/books/{borrowed_id}/loans", json={"borrower_name": "홍길동"}
    )
    assert loan_res.status_code == 201, loan_res.text

    res = client.get("/api/books")
    assert res.status_code == 200
    body = res.json()
    assert "books" in body
    books = body["books"]

    # 등록된 모든 책이 빠짐없이, 중복 없이 나타난다.
    assert len(books) == len(registered)
    assert sorted(b["id"] for b in books) == sorted(b["id"] for b in registered)

    # 모든 항목이 제목, 저자, 대여 상태를 가진다.
    for b in books:
        assert "title" in b and "author" in b and "status" in b
        assert isinstance(b["title"], str) and b["title"]
        assert b["status"] in ("대여 가능", "대여 중")

    by_id = {b["id"]: b for b in books}

    first = by_id[registered[0]["id"]]
    assert first["title"] == "파이썬 입문"
    assert first["author"] == "김철수"
    assert first["status"] == "대여 가능"
    assert first["borrower_name"] is None
    assert first["due_on"] is None

    second = by_id[registered[1]["id"]]
    assert second["title"] == "자바 기초"
    assert second["author"] is None
    assert second["status"] == "대여 가능"
    assert second["borrower_name"] is None
    assert second["due_on"] is None

    third = by_id[borrowed_id]
    assert third["title"] == "Clean Code"
    assert third["author"] == "Robert C. Martin"
    assert third["status"] == "대여 중"
    assert third["borrower_name"] == "홍길동"
    assert third["due_on"] == loan_res.json()["due_on"]


def test_AC_001_02_search_returns_only_titles_containing_query(client):
    # 제목 앞, 가운데, 끝에 검색어가 들어 있는 책
    front = add_book(client, "파이썬 입문", "김철수")
    middle = add_book(client, "실전 파이썬 프로그래밍")
    end = add_book(client, "고급 파이썬")
    # 제목에 검색어가 없는 책 (저자에만 들어 있거나 전혀 없는 경우)
    add_book(client, "자바 기초", "파이썬")
    add_book(client, "자료구조")
    add_book(client, "파이 만들기")

    # 대여 중인 책도 제목이 맞으면 검색 결과에 나와야 한다
    borrowed = add_book(client, "파이썬 데이터 분석")
    loan_res = client.post(
        f"/api/books/{borrowed['id']}/loans", json={"borrower_name": "홍길동"}
    )
    assert loan_res.status_code == 201, loan_res.text

    res = client.get("/api/books", params={"q": "파이썬"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert set(body.keys()) == {"books"}
    books = body["books"]

    returned_ids = sorted(b["id"] for b in books)
    expected_ids = sorted([front["id"], middle["id"], end["id"], borrowed["id"]])
    assert returned_ids == expected_ids

    # 돌아온 책은 모두 제목에 검색어를 포함한다
    for b in books:
        assert "파이썬" in b["title"]

    # 제목에 검색어가 없는 책은 하나도 포함되지 않는다
    returned_titles = {b["title"] for b in books}
    assert "자바 기초" not in returned_titles
    assert "자료구조" not in returned_titles
    assert "파이 만들기" not in returned_titles

    # 검색 결과의 책도 제목, 저자, 대여 상태를 함께 보여 준다
    by_id = {b["id"]: b for b in books}
    assert by_id[front["id"]]["author"] == "김철수"
    assert by_id[front["id"]]["status"] == "대여 가능"
    assert by_id[borrowed["id"]]["status"] == "대여 중"
    assert by_id[borrowed["id"]]["borrower_name"] == "홍길동"

    # 검색어 앞뒤 공백은 무시하고 같은 결과를 준다
    res_spaced = client.get("/api/books", params={"q": "  파이썬  "})
    assert res_spaced.status_code == 200
    assert sorted(b["id"] for b in res_spaced.json()["books"]) == expected_ids

    # 검색해도 전체 목록은 그대로다
    all_books = client.get("/api/books").json()["books"]
    assert len(all_books) == 7


def test_AC_001_03_search_without_match_returns_empty_list(client):
    add_book(client, "파이썬 입문", "김철수")
    add_book(client, "자바 기초")

    # 등록된 책이 있어도 제목에 검색어가 없으면 빈 목록을 돌려준다.
    res = client.get("/api/books", params={"q": "존재하지않는제목"})
    assert res.status_code == 200
    body = res.json()
    assert body == {"books": []}

    # 저자에만 들어 있는 검색어도 제목 검색 결과가 없으므로 빈 목록이다.
    res_author = client.get("/api/books", params={"q": "김철수"})
    assert res_author.status_code == 200
    assert res_author.json()["books"] == []

    # 빈 결과여도 책 데이터는 그대로 남아 있다.
    all_books = client.get("/api/books").json()["books"]
    assert len(all_books) == 2


def test_AC_001_04_search_ignores_english_case(client):
    add_book(client, "Python Basics", "Kim")
    add_book(client, "python cookbook")
    add_book(client, "자바 기초")
    add_book(client, "Clean CODE")

    # 소문자, 대문자, 섞인 검색어 모두 같은 결과를 돌려준다.
    expected_python = ["Python Basics", "python cookbook"]
    for q in ("python", "PYTHON", "pYtHoN", "Python"):
        assert _titles(client.get("/api/books", params={"q": q})) == expected_python

    # 제목의 대소문자와 반대인 검색어도 부분 일치로 찾는다.
    for q in ("code", "CLEAN code", "cLeAn CoDe"):
        assert _titles(client.get("/api/books", params={"q": q})) == ["Clean CODE"]

    for q in ("BASICS", "basics"):
        assert _titles(client.get("/api/books", params={"q": q})) == ["Python Basics"]

    # 대소문자를 무시해도 일치하지 않는 책은 돌려주지 않는다.
    assert client.get("/api/books", params={"q": "JAVA"}).json() == {"books": []}

    # 검색 결과의 제목은 저장한 원래 대소문자를 그대로 유지한다.
    books = client.get("/api/books", params={"q": "COOKBOOK"}).json()["books"]
    assert len(books) == 1
    assert books[0]["title"] == "python cookbook"
    assert books[0]["status"] == "대여 가능"
