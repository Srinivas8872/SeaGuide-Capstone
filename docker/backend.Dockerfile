FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    HOME=/app \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

RUN addgroup --system seaguide && adduser --system --ingroup seaguide seaguide

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend/app /app/backend/app
COPY docs/demo-company-knowledge /app/docs/demo-company-knowledge

RUN mkdir -p /app/storage/db /app/storage/chroma /app/.cache/huggingface \
    && chown -R seaguide:seaguide /app

USER seaguide

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
