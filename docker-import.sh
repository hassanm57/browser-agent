#!/usr/bin/env bash
# ==============================================================================
# Browser Agent - Offline Docker Importer and Runner (Linux/macOS)
# ==============================================================================
set -e

echo "=============================================================================="
echo "Browser Agent - Offline Docker Importer and Runner"
echo "=============================================================================="
echo ""

# Check Docker installation
if ! command -v docker &> /dev/null; then
    echo "[ERROR] Docker is not installed or not in PATH. Please install Docker."
    exit 1
fi

# Check for tarball
if [ ! -f "browser-agent.tar" ]; then
    echo "[ERROR] browser-agent.tar was not found in the current directory!"
    echo "Please place browser-agent.tar in the same folder as this script."
    exit 1
fi

# Stop any previously failed containers cleanly
docker compose down > /dev/null 2>&1 || true

# Clean any leftover empty mount directories created by earlier failed compose runs
rmdir trends.db intelligence.db pipeline_database.db pipeline_runs.db 2>/dev/null || true
rmdir sources.json countries.json keywords.json raw_sources.json 2>/dev/null || true

# Initialize .env
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo "[1/4] Creating .env from .env.example..."
        cp .env.example .env
        echo "[NOTICE] Created .env with default settings."
    else
        echo "[1/4] Generating default .env file..."
        cat <<EOF > .env
VLLM_BASE_URL=http://10.13.12.121:8000/v1
VLLM_API_KEY=EMPTY
LLM_MODEL=qwen3-14b
HEADLESS=true
USE_REAL_CHROME=false
ANONYMIZED_TELEMETRY=false
USE_PROXY=false
EOF
    fi
else
    echo "[1/4] Existing .env configuration detected."
fi

# Load images
echo ""
echo "[2/4] Loading Docker images from browser-agent.tar (this may take 1-2 minutes)..."
docker load -i browser-agent.tar

# Repair /app/docker-entrypoint.sh CRLF line endings inside legacy exported images if needed
docker rm -f tmp-fix-crlf tmp-agent-init > /dev/null 2>&1 || true
if docker run --rm --entrypoint sh browser-agent-backend:latest -c 'test "$(tr -cd "\r" < /app/docker-entrypoint.sh | wc -c)" -gt 0' 2>/dev/null; then
    echo "  * Repairing CRLF line endings inside loaded backend image entrypoint..."
    docker run --name tmp-fix-crlf --entrypoint sh browser-agent-backend:latest -c "sed -i 's/\r$//' /app/docker-entrypoint.sh && chmod +x /app/docker-entrypoint.sh"
    docker commit --change='ENTRYPOINT ["/app/docker-entrypoint.sh"]' --change='CMD ["python","-u","-m","uvicorn","app.backend.main:app","--host","0.0.0.0","--port","8083"]' tmp-fix-crlf browser-agent-backend:latest > /dev/null
    docker rm -f tmp-fix-crlf > /dev/null 2>&1 || true
fi

# Automatically create cookies folder and extract pre-packaged JSON datasets
echo ""
echo "[3/4] Initializing local files and cookies folder..."
if [ ! -d "cookies" ]; then
    mkdir -p cookies
    echo "  + Created empty cookies/ folder for Twitter/X credentials"
fi

# Extract baked JSON files from the image if they don't exist on host
if docker create --name tmp-agent-init browser-agent-backend:latest > /dev/null 2>&1; then
    if [ ! -f "sources.json" ]; then
        docker cp tmp-agent-init:/app/sources.json ./sources.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted sources.json from Docker image"
    fi
    if [ ! -f "countries.json" ]; then
        docker cp tmp-agent-init:/app/countries.json ./countries.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted countries.json from Docker image"
    fi
    if [ ! -f "keywords.json" ]; then
        docker cp tmp-agent-init:/app/keywords.json ./keywords.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted keywords.json from Docker image"
    fi
    if [ ! -f "raw_sources.json" ]; then
        docker cp tmp-agent-init:/app/raw_sources.json ./raw_sources.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted raw_sources.json from Docker image"
    fi
    docker rm -f tmp-agent-init > /dev/null 2>&1 || true
fi

# Ensure database file placeholders exist
touch trends.db intelligence.db pipeline_database.db pipeline_runs.db

# Start services
echo ""
echo "[4/4] Starting Browser Agent services with docker compose..."
docker compose up -d

echo ""
echo "=============================================================================="
echo "BROWSER AGENT IS RUNNING!"
echo ""
echo "Dashboard URL:   http://localhost:5173"
echo "Backend API:     http://localhost:8083"
echo ""
echo "To view live logs:   docker compose logs -f"
echo "To stop services:    docker compose down"
echo "=============================================================================="
