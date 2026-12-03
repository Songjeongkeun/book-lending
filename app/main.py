"""FastAPI 앱: API, /health, /version, 그리고 React 빌드 결과(정적 화면) 서빙."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routers import books

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIST = ROOT / "frontend" / "dist"

FALLBACK_HTML = (
    "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
    "<title>사내 도서 대여 서비스</title></head>"
    "<body><div id=\"root\"></div>"
    "<p>화면 빌드 결과(frontend/dist)가 없습니다. cd frontend &amp;&amp; npm run build 를 실행하세요.</p>"
    "</body></html>"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print("서버 접속 주소: http://localhost:8000", flush=True)
    yield


def create_app(dist_dir=None) -> FastAPI:
    dist = Path(dist_dir or os.environ.get("FRONTEND_DIST") or DEFAULT_DIST)
    app = FastAPI(title="사내 도서 대여 서비스", lifespan=lifespan)

    app.include_router(books.router)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/version")
    def version():
        return {"sha": os.environ.get("GIT_SHA", "unknown")}

    index_file = dist / "index.html"

    @app.get("/", include_in_schema=False)
    def index():
        if index_file.is_file():
            return FileResponse(index_file)
        return HTMLResponse(FALLBACK_HTML)

    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{filename}", include_in_schema=False)
    def root_static(filename: str):
        """dist 최상위의 그 밖의 정적 파일(favicon 등)."""
        candidate = dist / filename
        if candidate.is_file() and candidate.resolve().parent == dist.resolve():
            return FileResponse(candidate)
        return HTMLResponse("Not Found", status_code=404)

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    print("서버 접속 주소: http://localhost:8000", flush=True)
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
