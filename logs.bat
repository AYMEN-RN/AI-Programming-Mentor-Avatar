@echo off
REM View logs from all services

echo Viewing logs from all services...
echo Press Ctrl+C to stop viewing logs
echo.
timeout /t 2 /nobreak >nul

docker compose logs -f
