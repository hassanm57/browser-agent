#!/usr/bin/env bash
# ==============================================================================
# Browser Agent - Offline Docker Image Packager (Linux/macOS)
# ==============================================================================
set -e

echo "=============================================================================="
echo "Browser Agent - Offline Docker Image Packager"
echo "=============================================================================="
echo ""

# Check Docker installation
if ! command -v docker &> /dev/null; then
    echo "[ERROR] Docker is not installed or not in PATH. Please install Docker."
    exit 1
fi

# Build images
echo "[1/3] Building backend and frontend Docker images..."
docker compose build --no-cache --pull

# Save images to tarball
echo ""
echo "[2/3] Exporting images into browser-agent.tar (this may take 2-4 minutes)..."
docker save -o browser-agent.tar browser-agent-backend:latest browser-agent-frontend:latest

# Assemble distribution folder
echo ""
echo "[3/3] Assembling ready-to-copy deployment bundle: browser-agent-deploy/"
mkdir -p browser-agent-deploy
cp browser-agent.tar browser-agent-deploy/
cp docker-compose.yml browser-agent-deploy/
cp docker-import.bat browser-agent-deploy/
cp docker-import.sh browser-agent-deploy/
if [ -f ".env.example" ]; then
    cp .env.example browser-agent-deploy/
fi

echo ""
echo "=============================================================================="
echo "PACKAGING COMPLETE!"
echo ""
echo "You ONLY need to copy ONE folder to the target PC:"
echo "   ==> browser-agent-deploy/"
echo ""
echo "You DO NOT need to copy cookies, JSON files, or database files!"
echo "The import script automatically extracts all pre-packaged datasets and"
echo "creates the cookies folder on first run."
echo ""
echo "On the target PC, open 'browser-agent-deploy' and run: bash docker-import.sh"
echo "=============================================================================="
