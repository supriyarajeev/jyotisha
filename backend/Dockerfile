FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY jyotisha ./jyotisha
COPY ephe ./ephe
# MALLOC_ARENA_MAX keeps the allocator from opening a separate pool of memory for every worker thread, which it does not hand back.
ENV JYOTISHA_EPHE_PATH=/app/ephe PYTHONUNBUFFERED=1 MALLOC_ARENA_MAX=2
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser
EXPOSE 8000
# No access log, so place searches and request details are not written to logs.
# Proxy headers are trusted so the rate limiter sees the visitor's address behind the host's load balancer.
# One worker process, stated outright. Without it the server takes its worker count from WEB_CONCURRENCY when the host sets one,
# and each extra worker is a full second copy of the application in memory.
CMD ["sh", "-c", "uvicorn jyotisha.api:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-access-log --proxy-headers --forwarded-allow-ips='*'"]
