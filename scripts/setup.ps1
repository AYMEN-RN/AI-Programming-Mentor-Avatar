# Setup script for AI Programming Mentor (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "Setting up AI Programming Mentor..." -ForegroundColor Green

# Check if Docker is installed
try {
    docker --version | Out-Null
} catch {
    Write-Host "Docker is not installed. Please install Docker Desktop first." -ForegroundColor Red
    exit 1
}

# Check if Docker Compose is available
try {
    docker compose version | Out-Null
} catch {
    Write-Host "Docker Compose is not available. Please update Docker Desktop." -ForegroundColor Red
    exit 1
}

# Create necessary directories
Write-Host "Creating necessary directories..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path "ml_defect_detector\models" | Out-Null
New-Item -ItemType Directory -Force -Path "rag_module\vectorstore" | Out-Null
New-Item -ItemType Directory -Force -Path "rag_module\data\processed" | Out-Null

# Create .env file if it doesn't exist
if (-not (Test-Path .env)) {
    Write-Host "Creating .env file..." -ForegroundColor Cyan
    Copy-Item .env.example .env
    Write-Host ".env file created. Please update it with your settings." -ForegroundColor Green
}

Write-Host "Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Run 'docker compose up -d ollama' to start Ollama"
Write-Host "2. Run 'docker exec -it ai-mentor-ollama ollama pull llama3.2:latest' to download the LLM model"
Write-Host "3. Prepare RAG data (place chunks in rag_module/data/processed/python_chunks.jsonl)"
Write-Host "4. Build vector store: docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore"
Write-Host "5. Run 'docker compose up --build' to start all services"
Write-Host ""
Write-Host "Access the application at http://localhost:3000" -ForegroundColor Cyan
