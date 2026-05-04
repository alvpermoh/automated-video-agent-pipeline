FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements-common.txt .
# Usamos la caché de BuildKit para no descargar todo desde cero si añadimos una sola librería
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements-common.txt

# Create necessary directories
RUN mkdir -p data/jobs/pending data/jobs/processing data/jobs/completed data/temp data/output/cuarentena

# Copy source code
COPY src/engine/processor.py src/engine/processor.py

# Run the processor
CMD ["python", "src/engine/processor.py"]
