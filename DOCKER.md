# 🐳 Docker Deployment & Offline Distribution Guide

This document describes how to build, export, transfer, and run the **Trendline Intelligence Platform** using Docker.

---

## 📋 Overview

The platform is fully containerized into two optimized services:

1. **`browser-agent-backend`**:
   - Built on `mcr.microsoft.com/playwright/python:v1.49.0-noble`.
   - Pre-installs all Linux graphical, sandbox, and font libraries needed for headless Chromium automation.
   - Pre-downloads and bakes the `sentence-transformers/all-MiniLM-L6-v2` dense embedding model into the image for 100% offline startup.
   - Serves the FastAPI REST API and WebSocket telemetry stream on port `8083`.

2. **`browser-agent-frontend`**:
   - Built via multi-stage Node 22 + Nginx Alpine.
   - Compiles React 19 + TypeScript + Tailwind CSS into minified static assets.
   - Serves the dashboard with gzip compression and SPA routing fallback on port `5173`.
   - Reverse-proxies `/api/` and `/ws/` calls directly to the backend service.

---

## 📦 Option 1: Single-File Offline Deployment (`browser-agent.tar`)

Use this option to package the entire project on a master machine and run it on any target PC **without requiring internet access, compilation, or dependency installation**.

### Step 1: Export on Master Machine
1. Ensure Docker Desktop or Docker Engine is running on your machine.
2. Open a terminal in the project root and run:
   - **Windows**: Double-click or run `docker-export.bat`
   - **Linux / macOS**: Run `./docker-export.sh`
3. This creates a single archive: `browser-agent.tar` (containing both backend and frontend images).

### Step 2: Transfer Files to Target PC
Copy the following files to a folder on the target PC (via USB drive, shared drive, or SFTP):
```
target-pc-folder/
├── browser-agent.tar          (The exported Docker images)
├── docker-compose.yml         (The service definition)
├── docker-import.bat          (Windows launcher) OR docker-import.sh (Linux launcher)
├── .env.example               (Configuration template)
├── cookies/                   (Folder containing authenticated X.com accounts)
├── sources.json               (Configured news and RSS sources)
├── countries.json             (Country mappings)
├── keywords.json              (Synthesized intelligence dataset)
└── raw_sources.json           (Ingested headlines and tweets)
```

### Step 3: Launch on Target PC
1. Ensure Docker Desktop is installed on the target PC.
2. Run the import script:
   - **Windows**: Double-click or run `docker-import.bat`
   - **Linux / macOS**: Run `bash docker-import.sh`
3. The script will automatically:
   - Create `.env` from `.env.example` if not already present.
   - Initialize database and cookie volume placeholders.
   - Load the images (`docker load -i browser-agent.tar`).
   - Start the containers in the background (`docker compose up -d`).

### Step 4: Open Dashboard
* **Web Dashboard**: `http://localhost:5173`
* **Backend API**: `http://localhost:8083`
* **API Documentation**: `http://localhost:8083/docs`

---

## 🌐 Option 2: Build from Source with Docker Compose

If the target PC has an active internet connection:

```bash
# 1. Clone repository
git clone https://github.com/hassanm57/browser-agent.git
cd browser-agent

# 2. Configure environment
cp .env.example .env

# 3. Build and launch
docker compose up -d --build
```

---

## ⚙️ Environment Configuration (`.env`)

Configure the following variables in `.env` based on your network setup:

```ini
# ==============================================================================
# LLM Endpoint Configuration
# ==============================================================================

# If vLLM is running on another machine on your LAN:
VLLM_BASE_URL=http://10.13.12.121:8000/v1

# If vLLM is running on the SAME host PC:
# VLLM_BASE_URL=http://host.docker.internal:8000/v1

VLLM_API_KEY=EMPTY
LLM_MODEL=qwen3-14b

# ==============================================================================
# Browser Execution Settings
# ==============================================================================
# In Docker, always keep HEADLESS=true
HEADLESS=true
USE_REAL_CHROME=false
ANONYMIZED_TELEMETRY=false

# ==============================================================================
# Proxy Configuration (Optional)
# ==============================================================================
USE_PROXY=false
PROXY_SERVER=socks5://127.0.0.1:40000
PROXY_BYPASS=localhost,127.0.0.1,10.*,192.168.*
```

---

## 🛠️ Management Commands

```bash
# View live logs from all containers
docker compose logs -f

# View live backend logs only
docker compose logs -f backend

# View live frontend logs only
docker compose logs -f frontend

# Check status of running containers
docker compose ps

# Restart services
docker compose restart

# Stop all services (preserves database and files)
docker compose down

# Stop all services and remove volumes
docker compose down -v
```

---

## 🔍 Troubleshooting

### 1. Connecting to Local vLLM on the Same Host
* Docker containers run in an isolated network bridge. `localhost` inside a container refers to the container itself, not your Windows/Mac host.
* To reach a vLLM server running on your host machine, set:
  ```ini
  VLLM_BASE_URL=http://host.docker.internal:8000/v1
  ```
* The `extra_hosts` configuration in `docker-compose.yml` maps `host.docker.internal` to your host gateway automatically.

### 2. Port Conflicts
* If port `5173` or `8083` is already used by another service on the host PC:
  Edit `docker-compose.yml` and change the host port:
  ```yaml
  ports:
    - "8085:8083"  # Maps host port 8085 to container port 8083
  ```

### 3. Chromium Browser Memory
* Modern browser automation requires sufficient `/dev/shm` shared memory.
* `docker-compose.yml` pre-configures `shm_size: '2gb'`. If running without compose, always supply `--shm-size=2gb` to `docker run`.

### 4. Updating Authenticated X.com Accounts
* The `./cookies` folder is volume-mounted directly from the host.
* To add new accounts or refresh sessions, drop your `.json` storage state files directly into the `./cookies/` folder on the host machine.
