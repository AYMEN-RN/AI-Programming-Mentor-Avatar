# Backend Dockerfile for AI Programming Mentor
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install unified Python dependencies (CPU PyTorch + FastAPI + ML + RAG)
COPY backend/requirements-docker.txt /app/backend/requirements-docker.txt
RUN pip install --no-cache-dir -r /app/backend/requirements-docker.txt

# Copy application code
COPY backend/ /app/backend/
COPY ml_defect_detector/ /app/ml_defect_detector/
COPY rag_module/ /app/rag_module/

# Create necessary directories
RUN mkdir -p /app/ml_defect_detector/models \
    /app/rag_module/vectorstore \
    /app/rag_module/data/raw \
    /app/rag_module/data/processed

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/root/.cache/huggingface \
    TORCH_HOME=/root/.cache/torch

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["sh", "-c", "python -m backend.bootstrap && exec uvicorn backend.main:app --host 0.0.0.0 --port 8000"]
