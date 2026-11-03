#!/usr/bin/env bash
# ==============================================================================
# Browser Agent Backend - Container Entrypoint Script
# Automatically ensures cookies folder and baseline JSON datasets exist
# ==============================================================================
set -e

# 1. Ensure runtime directories exist
mkdir -p /app/cookies /app/logs

# 2. Self-healing dataset initialization:
# If host mounted empty volumes, restore default JSON datasets from baked /app/defaults
if [ -d "/app/defaults" ]; then
    if [ ! -s "/app/sources.json" ] && [ -f "/app/defaults/sources.json" ]; then
        cp /app/defaults/sources.json /app/sources.json
    fi
    if [ ! -s "/app/countries.json" ] && [ -f "/app/defaults/countries.json" ]; then
        cp /app/defaults/countries.json /app/countries.json
    fi
    if [ ! -s "/app/keywords.json" ] && [ -f "/app/defaults/keywords.json" ]; then
        cp /app/defaults/keywords.json /app/keywords.json
    fi
    if [ ! -s "/app/raw_sources.json" ] && [ -f "/app/defaults/raw_sources.json" ]; then
        cp /app/defaults/raw_sources.json /app/raw_sources.json
    fi
fi

# 3. Ensure minimal valid JSON exists if files were mounted completely empty
if [ ! -s "/app/keywords.json" ]; then
    echo '{"generated_at": "", "topics": []}' > /app/keywords.json
fi
if [ ! -s "/app/raw_sources.json" ]; then
    echo '{}' > /app/raw_sources.json
fi

# 4. Execute the main container command (Uvicorn server)
exec "$@"
