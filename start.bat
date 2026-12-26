@echo off
REM Quick start script - assumes Docker is already running and setup is complete

echo Starting AI Programming Mentor services...
echo.

REM Quick Docker check
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker Desktop is not running!
    echo Please start Docker Desktop first, then run this script again.
    pause
    exit /b 1
)

echo Starting all services...
docker compose up -d

echo.
echo Waiting for services to start...
timeout /t 15 /nobreak >nul

echo.
echo Services started!
echo.
echo Access the application at: http://localhost:3000
echo API Documentation: http://localhost:8000/docs
echo.
echo To view logs: docker compose logs -f
echo To stop: docker compose down
echo.

REM Ask if user wants to open browser
set /p open_browser="Open browser now? (Y/N): "
if /i "%open_browser%"=="Y" (
    start http://localhost:3000
)

echo.
pause
