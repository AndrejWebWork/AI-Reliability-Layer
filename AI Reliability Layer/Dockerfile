FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY reliability_core/ ./reliability_core/
COPY examples/ ./examples/
COPY config/ ./config/

# Create data directories
RUN mkdir -p /app/data /app/logs

# Expose metrics port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sqlite3; sqlite3.connect('/app/data/reliability.db')" || exit 1

# Run application
CMD ["python", "-m", "examples.api_server"]
