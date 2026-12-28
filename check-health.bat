@echo off
REM Health Check Script for AI Programming Mentor (Windows CMD)

echo ================================================
echo    AI Programming Mentor - Health Check
echo ================================================
echo.

REM Check Docker containers
echo Docker Containers:
echo.
docker compose ps
echo.
echo ================================================
echo.

REM Check Ollama
echo Ollama Service:
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 (
    echo   Status: Running
    echo   Downloaded Models:
    docker exec ai-mentor-ollama ollama list 2>nul
) else (
    echo   Status: Not responding
)
echo.
echo ================================================
echo.

REM Check Backend
echo Backend API:
curl -s http://localhost:8000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo   Status: Running
    echo   Details:
    curl -s http://localhost:8000/health
) else (
    echo   Status: Not responding
)
echo.
echo ================================================
echo.

REM Check Frontend
echo Frontend:
curl -s http://localhost:3000 >nul 2>&1
if %errorlevel% equ 0 (
    echo   Status: Running
    echo   URL: http://localhost:3000
) else (
    echo   Status: Not responding
)
echo.
echo ================================================
echo.

REM Check data files
echo Data Files:
if exist "rag_module\data\processed\python_chunks.jsonl" (
    echo   RAG Chunks: Found
) else (
    echo   RAG Chunks: Not found
)

if exist "rag_module\vectorstore\chroma_db" (
    echo   Vector Store: Exists
) else (
    echo   Vector Store: Not found
)

if exist "ml_defect_detector\models\codebert_python" (
    echo   CodeBERT Model: Found
) else (
    echo   CodeBERT Model: Not found (using static analysis only)
)
echo.
echo ================================================
echo.

REM Summary
echo Summary:
docker ps --filter "name=ai-mentor" --format "{{.Names}}" | findstr "ai-mentor-ollama" >nul
if %errorlevel% equ 0 (
    echo   ai-mentor-ollama: Running
) else (
    echo   ai-mentor-ollama: Not running
)

docker ps --filter "name=ai-mentor" --format "{{.Names}}" | findstr "ai-mentor-backend" >nul
if %errorlevel% equ 0 (
    echo   ai-mentor-backend: Running
) else (
    echo   ai-mentor-backend: Not running
)

docker ps --filter "name=ai-mentor" --format "{{.Names}}" | findstr "ai-mentor-frontend" >nul
if %errorlevel% equ 0 (
    echo   ai-mentor-frontend: Running
) else (
    echo   ai-mentor-frontend: Not running
)

echo.
echo ================================================
echo.

REM Check if all services are running
docker ps --filter "name=ai-mentor-ollama" | findstr "Up" >nul 2>&1
set ollama_up=%errorlevel%

docker ps --filter "name=ai-mentor-backend" | findstr "Up" >nul 2>&1
set backend_up=%errorlevel%

docker ps --filter "name=ai-mentor-frontend" | findstr "Up" >nul 2>&1
set frontend_up=%errorlevel%

if %ollama_up% equ 0 if %backend_up% equ 0 if %frontend_up% equ 0 (
    echo All systems operational!
    echo.
    echo Access: http://localhost:3000
) else (
    echo Some services are not running
    echo.
    echo To start services:
    echo   run.bat
    echo.
    echo To view logs:
    echo   docker compose logs -f
)

echo.
pause
