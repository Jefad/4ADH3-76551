# Stage 1
FROM python:3.10-slim as builder

ENV PIP_NO_CACHE_DIR=1

WORKDIR /booking_service

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
        build-essential && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --upgrade pip && \
    pip install --prefix=/install -r requirements.txt

# Stage 2
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /booking_service

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        lsb-release \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY --from=builder /install /usr/local

COPY --chown=appuser:appuser . .

RUN chmod -R 775 /booking_service

RUN chmod -R 555 /usr /bin /lib /opt

USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
