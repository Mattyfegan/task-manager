FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# API dependencies first so the layer caches independently of source changes.
COPY api/requirements.txt api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt

COPY . .

EXPOSE 8000

# api.main needs the repo root on sys.path, so it must run from /app.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
