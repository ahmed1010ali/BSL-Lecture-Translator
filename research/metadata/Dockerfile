FROM python:3.13.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
WORKDIR /audit
COPY research/metadata/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home audit
COPY research/metadata/convert_bsldict.py ./convert_bsldict.py
COPY research/metadata/test_converter.py ./test_converter.py
USER audit
ENTRYPOINT ["python", "/audit/convert_bsldict.py"]
