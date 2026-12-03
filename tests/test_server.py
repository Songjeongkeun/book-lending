from fastapi.testclient import TestClient

from app.main import create_app


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_version(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc123")
    res = client.get("/version")
    assert res.status_code == 200
    assert res.json() == {"sha": "abc123"}


def test_root_without_build_is_not_404(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]


def test_root_serves_index_and_assets(db_path, tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html><body>INDEX-PAGE</body></html>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log('hi')", encoding="utf-8")
    (dist / "favicon.svg").write_text("<svg/>", encoding="utf-8")
    with TestClient(create_app(dist_dir=dist)) as c:
        res = c.get("/")
        assert res.status_code == 200
        assert "INDEX-PAGE" in res.text
        assert c.get("/assets/app.js").status_code == 200
        assert c.get("/favicon.svg").status_code == 200
        assert c.get("/nothing.txt").status_code == 404
        assert c.get("/api/books").status_code == 200
