FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production \
    PORT=7860 \
    KERAS_HOME=/app/.keras_cache

WORKDIR /app

# System dependencies for OpenCV, Pillow, and PyAV audio decoding
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY datasets /app/datasets
COPY docs /app/docs

RUN mkdir -p /app/.keras_cache /app/backend/uploads /app/backend/audio_cache /app/backend/rag/chroma_db

EXPOSE 7860

# Single worker ensures APScheduler runs once; threads handle concurrent API traffic
CMD ["sh", "-c", "gunicorn 'backend.app:create_app()' --bind 0.0.0.0:${PORT:-7860} --workers 1 --threads 4 --timeout 180"]
