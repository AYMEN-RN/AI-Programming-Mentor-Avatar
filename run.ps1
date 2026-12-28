# Quick Run Script for AI Programming Mentor
# This script automates the entire setup and launch process

$ErrorActionPreference = "Stop"

Write-Host "╔═══════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   AI Programming Mentor - Automated Setup & Launch   ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Check Docker
Write-Host "🔍 Checking Docker..." -ForegroundColor Yellow
try {
    docker --version | Out-Null
    Write-Host "✅ Docker is installed" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker not found. Please install Docker Desktop:" -ForegroundColor Red
    Write-Host "   https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
    exit 1
}

# Check if Docker is running
try {
    docker ps | Out-Null
    Write-Host "✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

Write-Host ""

# Initial setup
if (-not (Test-Path .env)) {
    Write-Host "📝 Creating environment file..." -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host "✅ Environment file created" -ForegroundColor Green
}

# Create directories
Write-Host "📁 Creating directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "ml_defect_detector\models" | Out-Null
New-Item -ItemType Directory -Force -Path "rag_module\vectorstore" | Out-Null
New-Item -ItemType Directory -Force -Path "rag_module\data\processed" | Out-Null
Write-Host "✅ Directories created" -ForegroundColor Green

Write-Host ""

# Check if Ollama is already running
$ollamaRunning = docker ps --filter "name=ai-mentor-ollama" --format "{{.Names}}"
if ($ollamaRunning -ne "ai-mentor-ollama") {
    Write-Host "🚀 Starting Ollama service..." -ForegroundColor Yellow
    docker compose up -d ollama
    
    Write-Host "⏳ Waiting for Ollama to be ready (30 seconds)..." -ForegroundColor Yellow
    Start-Sleep -Seconds 30
    Write-Host "✅ Ollama is ready" -ForegroundColor Green
} else {
    Write-Host "✅ Ollama is already running" -ForegroundColor Green
}

Write-Host ""

# Check if model is downloaded
Write-Host "🔍 Checking if LLM model is downloaded..." -ForegroundColor Yellow
$modelExists = docker exec ai-mentor-ollama ollama list 2>$null | Select-String "llama3.2"

if (-not $modelExists) {
    Write-Host "📥 Downloading llama3.2 model (this will take a few minutes)..." -ForegroundColor Yellow
    docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
    Write-Host "✅ Model downloaded" -ForegroundColor Green
} else {
    Write-Host "✅ Model already downloaded" -ForegroundColor Green
}

Write-Host ""

# Check if vector store exists
$vectorStoreExists = Test-Path "rag_module\vectorstore\chroma_db"
if (-not $vectorStoreExists) {
    Write-Host "⚠️  Vector store not found" -ForegroundColor Yellow
    
    # Check if chunks file exists
    $chunksExist = Test-Path "rag_module\data\processed\python_chunks.jsonl"
    if ($chunksExist) {
        Write-Host "🔨 Building vector store from chunks..." -ForegroundColor Yellow
        docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
        Write-Host "✅ Vector store built" -ForegroundColor Green
    } else {
        Write-Host "⚠️  RAG data (python_chunks.jsonl) not found" -ForegroundColor Yellow
        Write-Host "   The system will work but RAG features will be limited" -ForegroundColor Yellow
        Write-Host "   Place your chunks file at: rag_module\data\processed\python_chunks.jsonl" -ForegroundColor Yellow
    }
} else {
    Write-Host "✅ Vector store exists" -ForegroundColor Green
}

Write-Host ""

# Start all services
Write-Host "🚀 Building and starting all services..." -ForegroundColor Yellow
Write-Host "   (First build will take 5-10 minutes)" -ForegroundColor Yellow
Write-Host ""

docker compose up --build -d

Write-Host ""
Write-Host "⏳ Waiting for services to be ready..." -ForegroundColor Yellow

# Wait for backend
$maxRetries = 30
$retryCount = 0
$backendReady = $false

while ($retryCount -lt $maxRetries -and -not $backendReady) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            $backendReady = $true
        }
    } catch {
        Start-Sleep -Seconds 2
        $retryCount++
        Write-Host "." -NoNewline
    }
}

if ($backendReady) {
    Write-Host ""
    Write-Host "✅ Backend is ready" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "⚠️  Backend might not be ready yet. Check logs: docker compose logs backend" -ForegroundColor Yellow
}

# Wait for frontend
Start-Sleep -Seconds 5
try {
    $response = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 2
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ Frontend is ready" -ForegroundColor Green
    }
} catch {
    Write-Host "⚠️  Frontend might not be ready yet. Check logs: docker compose logs frontend" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "╔═══════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║              🎉 Setup Complete! 🎉                    ║" -ForegroundColor Green
Write-Host "╚═══════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host ""
Write-Host "🌐 Access the application:" -ForegroundColor Cyan
Write-Host "   Frontend:  http://localhost:3000" -ForegroundColor White
Write-Host "   Backend:   http://localhost:8000" -ForegroundColor White
Write-Host "   API Docs:  http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "📋 Useful commands:" -ForegroundColor Cyan
Write-Host "   View logs:          docker compose logs -f" -ForegroundColor White
Write-Host "   Stop services:      docker compose down" -ForegroundColor White
Write-Host "   Restart:            docker compose restart" -ForegroundColor White
Write-Host "   Check status:       docker compose ps" -ForegroundColor White
Write-Host ""
Write-Host "🚀 Opening browser..." -ForegroundColor Yellow

Start-Sleep -Seconds 2
Start-Process "http://localhost:3000"

Write-Host ""
Write-Host "✨ Enjoy coding with your AI mentor! ✨" -ForegroundColor Magenta
