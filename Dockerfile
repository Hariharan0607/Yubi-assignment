FROM python:3.12.7-slim-bookworm
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY src ./src
COPY tests ./tests
COPY sample_data ./sample_data
COPY pytest.ini .
# default: end-to-end demo on sample data (< 1 minute). API: docker run -p 8000:8000 yieldforge uvicorn src.api.main:app --host 0.0.0.0
CMD ["python", "-m", "src.cli", "demo"]
