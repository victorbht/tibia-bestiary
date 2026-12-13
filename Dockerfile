FROM node:22-alpine AS frontend
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
COPY scripts/prepare_live_ocr.mjs scripts/live_ocr_assets.json ../scripts/
ENV VITE_API_BASE_URL=""
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/catalog.json ./catalog.json
COPY --from=frontend /build/frontend/dist /app/frontend
RUN useradd --uid 10001 --create-home tracker && mkdir /data && chown tracker:tracker /data
ENV BESTIARY_DATABASE_URL=sqlite:////data/bestiary.db
ENV BESTIARY_FRONTEND_DIR=/app/frontend
ENV BESTIARY_ONLINE=1
USER tracker
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
