FROM python:3.13.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    blender ffmpeg fonts-dejavu-core time \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends python3-numpy \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt /app/requirements.txt
COPY research/studio/requirements.txt /app/media-requirements.txt
RUN pip install --no-cache-dir -r requirements.txt -r media-requirements.txt \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /data/studio && chown app:app /data/studio
COPY --chown=app:app backend/ /app/
COPY --chown=app:app research/studio/ /tools/
USER app
ENV STUDIO_ROOT=/data/studio
CMD ["celery", "-A", "config", "worker", "-Q", "studio", "--concurrency=1", "--prefetch-multiplier=1", "--loglevel=INFO"]
