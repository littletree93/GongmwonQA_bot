# 저장소 루트에서:
#   docker build -t gongmwon-qa-api .
#   docker run -p 8765:8765 --env-file .env gongmwon-qa-api

FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

ENV PORT=8765
EXPOSE 8765

WORKDIR /app/code
CMD uvicorn webhook_app:app --host 0.0.0.0 --port ${PORT}
