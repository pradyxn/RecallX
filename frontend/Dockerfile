FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements-frontend.txt ./requirements-frontend.txt
RUN python -m pip install --upgrade pip \
    && pip install -r requirements-frontend.txt

COPY frontend ./frontend
COPY scripts ./scripts
COPY data/demo_incidents ./data/demo_incidents
COPY .streamlit ./.streamlit

EXPOSE 8501
CMD ["streamlit", "run", "frontend/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
