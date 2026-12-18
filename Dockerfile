FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements-backend.txt ./requirements-backend.txt
RUN python -m pip install --upgrade pip \
    && pip install -r requirements-backend.txt

COPY backend ./backend
COPY data/demo_incidents ./data/demo_incidents
RUN mkdir -p /app/data

EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
