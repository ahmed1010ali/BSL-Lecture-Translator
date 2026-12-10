FROM python:3.13.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* && useradd --uid 10001 --create-home media
WORKDIR /tool
COPY backend/processing/compositing.py /tool/compositing.py
USER media
ENTRYPOINT ["python", "-c", "import json; from compositing import synthetic_composite; print(json.dumps(synthetic_composite('/output')))" ]
