@echo off
REM Stop all services

echo Stopping AI Programming Mentor services...
echo.

docker compose down

echo.
echo All services stopped!
echo.
echo To start again: start.bat or run.bat
echo.
pause
