@echo off
setlocal enabledelayedexpansion

echo ==============================================================================
echo Browser Agent - Offline Docker Importer and Runner
echo ==============================================================================
echo.

:: Step 1: Check Docker installation
where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Docker command not found. Please ensure Docker Desktop is installed and running.
    pause
    exit /b 1
)

:: Step 2: Verify tar file exists
if not exist "browser-agent.tar" (
    echo [ERROR] browser-agent.tar was not found in the current folder!
    echo Please ensure browser-agent.tar is in the same directory as this script.
    pause
    exit /b 1
)

:: Step 3: Ensure environment configuration file exists
if not exist ".env" (
    if exist ".env.example" (
        echo [1/4] Creating .env from .env.example...
        copy .env.example .env >nul
        echo [NOTICE] Created .env with default settings.
    ) else (
        echo [1/4] Generating default .env file...
        (
            echo VLLM_BASE_URL=http://10.13.12.121:8000/v1
            echo VLLM_API_KEY=EMPTY
            echo LLM_MODEL=qwen3-14b
            echo HEADLESS=true
            echo USE_REAL_CHROME=false
            echo ANONYMIZED_TELEMETRY=false
            echo USE_PROXY=false
        ) > .env
    )
) else (
    echo [1/4] Existing .env configuration detected.
)

:: Step 4: Load Docker images from tarball
echo.
echo [2/4] Loading Docker images from browser-agent.tar (this may take 1-2 minutes)...
docker load -i browser-agent.tar
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to load Docker images.
    pause
    exit /b %ERRORLEVEL%
)

:: Step 5: Automatically create cookies directory and extract pre-packaged JSON datasets
echo.
echo [3/4] Initializing local files and cookies folder...
if not exist "cookies" (
    mkdir cookies
    echo   + Created empty cookies/ folder for Twitter/X credentials
)

:: Extract pre-packaged datasets directly from the loaded Docker image if missing on the host
docker rm -f tmp-agent-init >nul 2>&1
docker create --name tmp-agent-init browser-agent-backend:latest >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    if not exist "sources.json" (
        docker cp tmp-agent-init:/app/sources.json ./sources.json >nul 2>&1
        echo   + Auto-extracted sources.json from Docker image
    )
    if not exist "countries.json" (
        docker cp tmp-agent-init:/app/countries.json ./countries.json >nul 2>&1
        echo   + Auto-extracted countries.json from Docker image
    )
    if not exist "keywords.json" (
        docker cp tmp-agent-init:/app/keywords.json ./keywords.json >nul 2>&1
        echo   + Auto-extracted keywords.json from Docker image
    )
    if not exist "raw_sources.json" (
        docker cp tmp-agent-init:/app/raw_sources.json ./raw_sources.json >nul 2>&1
        echo   + Auto-extracted raw_sources.json from Docker image
    )
    docker rm -f tmp-agent-init >nul 2>&1
)

:: Ensure database file placeholders exist
if not exist "trends.db" type nul > "trends.db"
if not exist "intelligence.db" type nul > "intelligence.db"
if not exist "pipeline_database.db" type nul > "pipeline_database.db"
if not exist "pipeline_runs.db" type nul > "pipeline_runs.db"

:: Step 6: Start the services
echo.
echo [4/4] Starting Browser Agent services with docker compose...
docker compose up -d
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to start Docker services.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo ==============================================================================
echo BROWSER AGENT IS RUNNING!
echo.
echo Dashboard URL:   http://localhost:5173
echo Backend API:     http://localhost:8083
echo.
echo To view live logs:   docker compose logs -f
echo To stop services:    docker compose down
echo ==============================================================================
echo.
pause
