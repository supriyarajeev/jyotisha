FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY jyotisha ./jyotisha
COPY ephe ./ephe
ENV JYOTISHA_EPHE_PATH=/app/ephe
EXPOSE 8000
CMD ["uvicorn", "jyotisha.api:app", "--host", "0.0.0.0", "--port", "8000"]
