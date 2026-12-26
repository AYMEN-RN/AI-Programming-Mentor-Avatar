@echo off
REM Setup script for AI Programming Mentor (Windows CMD)

echo Setting up AI Programming Mentor...
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed
    echo Please install Docker Desktop first from:
    echo https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)
echo OK: Docker is installed

REM Check if Docker Compose is available
docker compose version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker Compose is not available
    echo Please update Docker Desktop
    pause
    exit /b 1
)
echo OK: Docker Compose is available

REM Create necessary directories
echo.
echo Creating necessary directories...
if not exist "ml_defect_detector\models" mkdir "ml_defect_detector\models"
if not exist "rag_module\vectorstore" mkdir "rag_module\vectorstore"
if not exist "rag_module\data\processed" mkdir "rag_module\data\processed"
echo OK: Directories created

REM Create .env file if it doesn't exist
if not exist ".env" (
    if exist ".env.example" (
        echo.
        echo Creating .env file...
        copy ".env.example" ".env" >nul
        echo OK: .env file created
        echo Please update it with your settings if needed
    )
)

echo.
echo Setup complete!
echo.
echo Next steps:
echo 1. Run 'docker compose up -d ollama' to start Ollama
echo 2. Run 'docker exec -it ai-mentor-ollama ollama pull llama3.2:latest' to download the LLM model
echo 3. Prepare RAG data (place chunks in rag_module\data\processed\python_chunks.jsonl)
echo 4. Build vector store: docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
echo 5. Run 'docker compose up --build' to start all services
echo.
echo Or simply run: run.bat (to do everything automatically)
echo.
echo Access the application at http://localhost:3000
echo.
pause
