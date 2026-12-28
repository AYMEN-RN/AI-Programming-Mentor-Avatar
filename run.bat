@echo off
REM Quick Run Script for AI Programming Mentor (Windows CMD)
REM This script automates the entire setup and launch process

echo ========================================================
echo    AI Programming Mentor - Automated Setup ^& Launch
echo ========================================================
echo.

REM Check Docker
echo [1/7] Checking Docker...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed
    echo Please install Docker Desktop from: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)
echo OK: Docker is installed

REM Check if Docker is running with retry logic
echo [1/7] Checking if Docker Desktop is running...
set retry_count=0
set max_retries=3

:check_docker
docker info >nul 2>&1
if %errorlevel% equ 0 (
    echo OK: Docker Desktop is running
    goto docker_running
)

set /a retry_count+=1
if %retry_count% gtr %max_retries% (
    echo.
    echo ERROR: Docker Desktop is NOT running!
    echo.
    echo Please:
    echo   1. Open Docker Desktop from Start Menu
    echo   2. Wait until you see "Docker Desktop is running"
    echo   3. Look for the whale icon in system tray
    echo   4. Run this script again
    echo.
    echo Current attempt: %retry_count% of %max_retries%
    pause
    exit /b 1
)

echo Waiting for Docker Desktop... (attempt %retry_count% of %max_retries%)
timeout /t 5 /nobreak >nul
goto check_docker

:docker_running
echo.

REM Create directories
echo [2/7] Creating directories...
if not exist "ml_defect_detector\models" mkdir "ml_defect_detector\models"
if not exist "rag_module\vectorstore" mkdir "rag_module\vectorstore"
if not exist "rag_module\data\processed" mkdir "rag_module\data\processed"
echo OK: Directories created
echo.

REM Create .env file
echo [3/7] Checking environment file...
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo OK: Created .env file
    ) else (
        echo WARNING: .env.example not found, skipping
    )
) else (
    echo OK: .env already exists
)
echo.

REM Start Ollama
echo [4/7] Starting Ollama service...
docker compose ps | findstr "ai-mentor-ollama" | findstr "Up" >nul 2>&1
if %errorlevel% neq 0 (
    echo Starting Ollama container...
    docker compose up -d ollama
    echo Waiting for Ollama to initialize (30 seconds)...
    timeout /t 30 /nobreak >nul
    echo OK: Ollama started
) else (
    echo OK: Ollama already running
)
echo.

REM Download model
echo [5/7] Checking LLM model...
docker exec ai-mentor-ollama ollama list 2>nul | findstr "llama3.2" >nul
if %errorlevel% neq 0 (
    echo Downloading llama3.2 model (this will take a few minutes)...
    docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
    echo OK: Model downloaded
) else (
    echo OK: Model already downloaded
)
echo.

REM Check vector store
echo [6/7] Checking vector store...
if exist "rag_module\vectorstore\chroma_db" (
    echo OK: Vector store exists
) else (
    if exist "rag_module\data\processed\python_chunks.jsonl" (
        echo Building vector store from chunks...
        docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
        echo OK: Vector store built
    ) else (
        echo WARNING: RAG data not found
        echo The system will work but RAG features will be limited
        echo Place your chunks file at: rag_module\data\processed\python_chunks.jsonl
    )
)
echo.

REM Start all services
echo [7/7] Building and starting all services...
echo (First build will take 5-10 minutes)
echo.
docker compose up --build -d

echo.
echo Waiting for services to be ready...
timeout /t 10 /nobreak >nul

REM Check backend
echo Checking backend...
curl -s http://localhost:8000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo OK: Backend is ready
) else (
    echo WARNING: Backend might not be ready yet
    echo Check logs: docker compose logs backend
)

REM Check frontend
timeout /t 5 /nobreak >nul
echo Checking frontend...
curl -s http://localhost:3000 >nul 2>&1
if %errorlevel% equ 0 (
    echo OK: Frontend is ready
) else (
    echo WARNING: Frontend might not be ready yet
    echo Check logs: docker compose logs frontend
)

echo.
echo ========================================================
echo              Setup Complete!
echo ========================================================
echo.
echo Access the application:
echo   Frontend:  http://localhost:3000
echo   Backend:   http://localhost:8000
echo   API Docs:  http://localhost:8000/docs
echo.
echo Useful commands:
echo   View logs:          docker compose logs -f
echo   Stop services:      docker compose down
echo   Restart:            docker compose restart
echo   Check status:       docker compose ps
echo.
echo Opening browser...
timeout /t 2 /nobreak >nul
start http://localhost:3000

echo.
echo Enjoy coding with your AI mentor!
pause
