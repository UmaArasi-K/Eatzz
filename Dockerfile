FROM node:22-alpine AS frontend-build
WORKDIR /srv/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
WORKDIR /srv/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev
COPY backend/app ./app
COPY twiggy_genie_v1 /srv/twiggy_genie_v1
COPY --from=frontend-build /srv/frontend/dist /srv/frontend/dist
RUN useradd --create-home eatzz && chown -R eatzz /srv
USER eatzz
EXPOSE 8000
CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
