@echo off
setlocal enabledelayedexpansion

echo ==============================================================================
echo Browser Agent - Offline Docker Image Packager
echo ==============================================================================
echo.

:: Step 1: Check Docker installation
where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Docker command not found. Please ensure Docker Desktop is installed and running.
    pause
    exit /b 1
)

:: Step 2: Build both backend and frontend images
echo [1/3] Building backend and frontend Docker images...
echo.
docker compose build
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Docker build failed. Please check the logs above for build errors.
    pause
    exit /b %ERRORLEVEL%
)

:: Step 3: Export both images into a single self-contained tarball
echo.
echo [2/3] Exporting images into browser-agent.tar (this may take 2-4 minutes)...
docker save -o browser-agent.tar browser-agent-backend:latest browser-agent-frontend:latest
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Failed to save Docker images to tar archive.
    pause
    exit /b %ERRORLEVEL%
)

:: Step 4: Assemble a self-contained deployment folder
echo.
echo [3/3] Assembling ready-to-copy deployment bundle: browser-agent-deploy\
if not exist "browser-agent-deploy" mkdir browser-agent-deploy
copy /y "browser-agent.tar" "browser-agent-deploy\browser-agent.tar" >nul
copy /y "docker-compose.yml" "browser-agent-deploy\docker-compose.yml" >nul
copy /y "docker-import.bat" "browser-agent-deploy\docker-import.bat" >nul
copy /y "docker-import.sh" "browser-agent-deploy\docker-import.sh" >nul
if exist ".env.example" copy /y ".env.example" "browser-agent-deploy\.env.example" >nul

echo.
echo ==============================================================================
echo PACKAGING COMPLETE!
echo.
echo You ONLY need to copy ONE folder to the target PC:
echo    ==^> browser-agent-deploy\
echo.
echo You DO NOT need to copy cookies, JSON files, or database files!
echo The import script automatically extracts all pre-packaged datasets and
echo creates the cookies folder on first run.
echo.
echo On the target PC, open 'browser-agent-deploy' and run: docker-import.bat
echo ==============================================================================
echo.
pause
