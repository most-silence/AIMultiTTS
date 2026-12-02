FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AIMTTS_SERVER_HOST=0.0.0.0 \
    AIMTTS_DB_URL=sqlite:////data/aimultitts.db \
    AIMTTS_CACHE_DIR=/data/cache \
    AIMTTS_KITTEN_MODEL_PATH=/models/kitten-tts-2-mini

WORKDIR /app

# Keep the default image lean. kittenml pulls torch + CUDA wheels (>1 GB) and
# is only needed when actually synthesizing with KittenTTS Mini.
ARG WITH_KITTEN=0

COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install --no-cache-dir --disable-pip-version-check . \
    && if [ "$WITH_KITTEN" = "1" ]; then \
         python -m pip install --no-cache-dir --disable-pip-version-check ".[kitten]"; \
       fi \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /data/cache /models \
    && chown -R app:app /data /models

USER app

EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/api/health', timeout=3)"

CMD ["python", "-m", "uvicorn", "aimultitts.main:app", "--host", "0.0.0.0", "--port", "8787"]
