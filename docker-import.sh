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

# Automatically create cookies folder and extract pre-packaged JSON datasets
echo ""
echo "[3/4] Initializing local files and cookies folder..."
if [ ! -d "cookies" ]; then
    mkdir -p cookies
    echo "  + Created empty cookies/ folder for Twitter/X credentials"
fi

# Extract baked JSON files from the image if they don't exist on host
if docker create --name _tmp_agent_init browser-agent-backend:latest > /dev/null 2>&1; then
    if [ ! -f "sources.json" ]; then
        docker cp _tmp_agent_init:/app/sources.json ./sources.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted sources.json from Docker image"
    fi
    if [ ! -f "countries.json" ]; then
        docker cp _tmp_agent_init:/app/countries.json ./countries.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted countries.json from Docker image"
    fi
    if [ ! -f "keywords.json" ]; then
        docker cp _tmp_agent_init:/app/keywords.json ./keywords.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted keywords.json from Docker image"
    fi
    if [ ! -f "raw_sources.json" ]; then
        docker cp _tmp_agent_init:/app/raw_sources.json ./raw_sources.json > /dev/null 2>&1 || true
        echo "  + Auto-extracted raw_sources.json from Docker image"
    fi
    docker rm -f _tmp_agent_init > /dev/null 2>&1 || true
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
