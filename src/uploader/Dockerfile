FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements from root
COPY requirements-common.txt .
RUN pip install --no-cache-dir -r requirements-common.txt

# Copy source code
COPY src/uploader/ /app/src/uploader/
# We expect data and claves to be mounted as volumes

ENV PYTHONPATH=/app
CMD ["python", "src/uploader/bot.py"]
