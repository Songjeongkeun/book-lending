# 1단계: React 화면 빌드
FROM node:20-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# 2단계: FastAPI 서버 + 빌드된 화면
FROM python:3.12-slim
WORKDIR /srv
ARG GIT_SHA=unknown
ENV GIT_SHA=${GIT_SHA} \
    PYTHONUNBUFFERED=1 \
    BOOKS_DB_PATH=/data/books.db \
    FRONTEND_DIST=/srv/static

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY --from=frontend /frontend/dist ./static
RUN mkdir -p /data

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
