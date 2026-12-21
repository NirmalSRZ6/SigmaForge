FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/src ./src
COPY frontend/index.html frontend/vite.config.js frontend/tsconfig.json ./
RUN VITE_DEMO=1 npm run build

FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check && useradd -m forge
COPY backend/app ./app
COPY --from=ui /ui/dist ./public
USER forge
EXPOSE 10000
CMD ["sh", "-c", "exec python -m uvicorn app.demo:production --factory --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --limit-concurrency 40 --no-access-log"]
