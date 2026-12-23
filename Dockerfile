# ==============================================================================
# Browser Agent Intelligence Pipeline - Backend Dockerfile
# Base: Official Microsoft Playwright image with Python and pre-installed browser dependencies
# ==============================================================================
FROM mcr.microsoft.com/playwright/python:v1.49.0-noble

# Prevent Python from buffering stdout/stderr and writing bytecode (.pyc)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive \
    HEADLESS=true \
    USE_REAL_CHROME=false \
    ANONYMIZED_TELEMETRY=false

# Set container working directory
WORKDIR /app

# Install essential system utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker layer caching
COPY requirements.txt /app/requirements.txt

# Upgrade pip and install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Install Playwright Chromium browser engine inside the container
# Install Playwright Chromium browser engine inside the container
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir playwright
RUN playwright install chromium

# Pre-download the default SentenceTransformer model so offline deployment needs no internet access
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy application source files
COPY . /app

# Ensure runtime directories exist and store baked dataset defaults for automatic host recovery
RUN mkdir -p /app/cookies /app/logs /app/defaults && \
    cp /app/sources.json /app/defaults/ 2>/dev/null || true && \
    cp /app/countries.json /app/defaults/ 2>/dev/null || true && \
    cp /app/keywords.json /app/defaults/ 2>/dev/null || true && \
    cp /app/raw_sources.json /app/defaults/ 2>/dev/null || true && \
    sed -i 's/\r$//' /app/docker-entrypoint.sh && \
    chmod +x /app/docker-entrypoint.sh

# Expose backend API and WebSocket telemetry port
EXPOSE 8083

# Set entrypoint to auto-initialize volume mounts and cookies
ENTRYPOINT ["/app/docker-entrypoint.sh"]

# Run the FastAPI server via Uvicorn
CMD ["python", "-u", "-m", "uvicorn", "app.backend.main:app", "--host", "0.0.0.0", "--port", "8083"]
