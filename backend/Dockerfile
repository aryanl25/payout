FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml /app/
COPY apps /app/apps
COPY config /app/config
COPY manage.py /app/manage.py

RUN pip install --no-cache-dir -e .

EXPOSE 8000
