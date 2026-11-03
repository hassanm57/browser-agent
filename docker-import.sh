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

# Initialize .env
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo "[1/4] Creating .env from .env.example..."
        cp .env.example .env
        echo "[NOTICE] Created .env. Please update VLLM_BASE_URL if your vLLM server is on another IP."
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
    echo "[1/4] Existing .env file found."
fi

# Initialize persistent files to prevent Docker from creating them as directories
echo "[2/4] Initializing volume placeholders..."
mkdir -p cookies
touch trends.db intelligence.db pipeline_database.db pipeline_runs.db
if [ ! -f "keywords.json" ]; then
    echo '{"generated_at": "", "topics": []}' > keywords.json
fi
if [ ! -f "raw_sources.json" ]; then
    echo '{}' > raw_sources.json
fi

# Load images
echo ""
echo "[3/4] Loading Docker images from browser-agent.tar (this may take 1-2 minutes)..."
docker load -i browser-agent.tar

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
