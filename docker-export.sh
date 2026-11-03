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
docker compose build

# Save images to tarball
echo ""
echo "[2/3] Exporting images into browser-agent.tar (this may take 2-4 minutes)..."
docker save -o browser-agent.tar browser-agent-backend:latest browser-agent-frontend:latest

# Verify output
echo ""
echo "[3/3] Verifying generated archive..."
if [ -f "browser-agent.tar" ]; then
    ARCHIVE_SIZE=$(du -h browser-agent.tar | cut -f1)
    echo "Archive created: browser-agent.tar ($ARCHIVE_SIZE)"
fi

echo ""
echo "=============================================================================="
echo "PACKAGING COMPLETE!"
echo ""
echo "To deploy on another PC without internet:"
echo "1. Copy the following files/folders to the new PC:"
echo "   - browser-agent.tar"
echo "   - docker-compose.yml"
echo "   - docker-import.sh"
echo "   - .env.example"
echo "   - cookies/ (folder with authenticated accounts)"
echo "   - sources.json, countries.json, keywords.json, raw_sources.json"
echo ""
echo "2. On the new PC, run: bash docker-import.sh"
echo "=============================================================================="
