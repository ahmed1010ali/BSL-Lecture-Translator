FROM bsl-avatar-quality:0.31
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libportaudio2 libgles2 \
    && rm -rf /var/lib/apt/lists/*
COPY research/phase32/requirements.txt /tmp/capture-requirements.txt
RUN pip install --no-cache-dir -r /tmp/capture-requirements.txt && pip check
COPY --chown=app:app backend/ /app/
COPY --chown=app:app research/phase32/ /capture-tools/
COPY --chown=app:app provenance/phase32-models.json /model-pins.json
ENV CAPTURE_MODEL_ROOT=/models PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/mpl
USER app
CMD ["celery", "-A", "config", "worker", "-Q", "capture", "--concurrency=1", "--prefetch-multiplier=1", "--loglevel=INFO"]
