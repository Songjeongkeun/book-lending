import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setenv("BOOKS_DB_PATH", str(path))
    return path


@pytest.fixture
def client(db_path):
    with TestClient(create_app()) as c:
        yield c


def add_book(client, title="책", author=None):
    body = {"title": title}
    if author is not None:
        body["author"] = author
    res = client.post("/api/books", json=body)
    assert res.status_code == 201, res.text
    return res.json()
