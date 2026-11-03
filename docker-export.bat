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

:: Step 4: Summary of exported package
echo.
echo [3/3] Verifying generated archive...
if exist "browser-agent.tar" (
    for %%F in ("browser-agent.tar") do set FILE_SIZE=%%~zF
    set /a FILE_SIZE_MB=!FILE_SIZE! / 1048576
    echo Archive created: browser-agent.tar (!FILE_SIZE_MB! MB)
)

echo.
echo ==============================================================================
echo PACKAGING COMPLETE!
echo.
echo To deploy on another PC without internet:
echo 1. Copy the following files/folders to the new PC:
echo    - browser-agent.tar
echo    - docker-compose.yml
echo    - docker-import.bat (for Windows) or docker-import.sh (for Linux)
echo    - .env.example
echo    - cookies/ (folder with authenticated X.com accounts)
echo    - sources.json, countries.json, keywords.json, raw_sources.json
echo.
echo 2. On the new PC, double-click or run: docker-import.bat
echo ==============================================================================
echo.
pause
