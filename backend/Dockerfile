FROM python:3.12-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev

COPY requirements.txt .

RUN pip install --upgrade pip

RUN pip wheel \
    --wheel-dir /wheels \
    -r requirements.txt

# --------------------------------------------------

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /wheels /wheels

RUN pip install \
    --no-cache-dir \
    /wheels/*

COPY . .

RUN useradd -m appuser

RUN mkdir -p /app/logs
RUN mkdir -p /app/uploads

RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s \
CMD curl -f http://localhost:8000/health || exit 1

CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "-w", "4", "-b", "0.0.0.0:8000", "app.main:app"]