# Embedding experiments for the retrieval study. Research only: never used by the API or CI.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/home/lab/.cache/huggingface

RUN useradd --create-home --uid 10001 lab \
    && mkdir -p /home/lab/.cache/huggingface /workspace \
    && chown -R lab /home/lab /workspace

WORKDIR /workspace

# CPU-only PyTorch first, so the default (much larger, GPU) build is never pulled in.
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt

USER lab
