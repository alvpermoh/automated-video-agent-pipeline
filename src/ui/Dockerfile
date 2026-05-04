FROM python:3.11-slim

WORKDIR /app

# Copy requirements from the root (assuming build context is the project root)
COPY requirements-common.txt .

RUN pip install --no-cache-dir -r requirements-common.txt

# Copy the UI source code
COPY src/ui/ ./src/ui/

# Set Python path to find src
ENV PYTHONPATH=/app

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

ENTRYPOINT ["streamlit", "run", "src/ui/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
