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

:: Step 3: Ensure environment file exists
if not exist ".env" (
    if exist ".env.example" (
        echo [1/4] Creating .env from .env.example...
        copy .env.example .env >nul
        echo [NOTICE] Created .env with default settings.
        echo Edit .env to customize VLLM_BASE_URL if your vLLM server is on another IP.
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
    echo [1/4] Existing .env file found.
)

:: Step 4: Ensure persistent database files and directories exist (prevents Docker from creating them as directories)
echo [2/4] Initializing volume placeholders...
if not exist "cookies" mkdir cookies
if not exist "trends.db" type nul > "trends.db"
if not exist "intelligence.db" type nul > "intelligence.db"
if not exist "pipeline_database.db" type nul > "pipeline_database.db"
if not exist "pipeline_runs.db" type nul > "pipeline_runs.db"
if not exist "keywords.json" echo {"generated_at": "", "topics": []} > "keywords.json"
if not exist "raw_sources.json" echo {} > "raw_sources.json"

:: Step 5: Load images into Docker
echo.
echo [3/4] Loading Docker images from browser-agent.tar (this may take 1-2 minutes)...
docker load -i browser-agent.tar
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to load Docker images.
    pause
    exit /b %ERRORLEVEL%
)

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
