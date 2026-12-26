@echo off
REM Troubleshooting script for AI Programming Mentor

echo ========================================================
echo    AI Programming Mentor - Troubleshooting
echo ========================================================
echo.

echo [1/5] Checking Docker Installation...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo   ERROR: Docker is not installed
    echo   Download from: https://www.docker.com/products/docker-desktop
    goto end
) else (
    echo   OK: Docker is installed
    docker --version
)
echo.

echo [2/5] Checking Docker Desktop Status...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo   ERROR: Docker Desktop is NOT running!
    echo.
    echo   Solution:
    echo   1. Press Windows Key
    echo   2. Type "Docker Desktop"
    echo   3. Open it and wait for "Docker Desktop is running"
    echo   4. Run this script again
    goto end
) else (
    echo   OK: Docker Desktop is running
)
echo.

echo [3/5] Checking Port Availability...
netstat -ano | findstr ":3000" >nul
if %errorlevel% equ 0 (
    echo   WARNING: Port 3000 is in use
    echo   Process using port 3000:
    netstat -ano | findstr ":3000"
    echo   To kill: taskkill /PID ^<PID^> /F
) else (
    echo   OK: Port 3000 is available
)

netstat -ano | findstr ":8000" >nul
if %errorlevel% equ 0 (
    echo   WARNING: Port 8000 is in use
    echo   Process using port 8000:
    netstat -ano | findstr ":8000"
) else (
    echo   OK: Port 8000 is available
)

netstat -ano | findstr ":11434" >nul
if %errorlevel% equ 0 (
    echo   WARNING: Port 11434 is in use (Ollama might already be running)
) else (
    echo   OK: Port 11434 is available
)
echo.

echo [4/5] Checking Container Status...
docker compose ps 2>nul
echo.

echo [5/5] Checking Service Health...

echo.
echo --- Ollama ---
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 (
    echo   Status: Running
    docker exec ai-mentor-ollama ollama list 2>nul
) else (
    echo   Status: Not running or not responding
)

echo.
echo --- Backend ---
curl -s http://localhost:8000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo   Status: Running
    curl -s http://localhost:8000/health
) else (
    echo   Status: Not running or not responding
)

echo.
echo --- Frontend ---
curl -s http://localhost:3000 >nul 2>&1
if %errorlevel% equ 0 (
    echo   Status: Running
    echo   URL: http://localhost:3000
) else (
    echo   Status: Not running or not responding
)

echo.
echo ========================================================
echo.

echo Recommendations:
echo.

docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo 1. START DOCKER DESKTOP FIRST!
    echo    - Open Docker Desktop from Start Menu
    echo    - Wait until it shows "running"
    echo.
)

docker compose ps 2>nul | findstr "Up" >nul
if %errorlevel% neq 0 (
    echo 2. START THE SERVICES:
    echo    run.bat        (full setup)
    echo    start.bat      (quick start)
    echo.
)

echo 3. VIEW LOGS IF ISSUES:
echo    logs.bat
echo    docker compose logs backend
echo.

echo 4. CHECK HEALTH AGAIN:
echo    check-health.bat
echo.

:end
pause
