# Health Check Script for AI Programming Mentor

Write-Host "╔═══════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   AI Programming Mentor - Health Check       ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Check Docker containers
Write-Host "🐳 Docker Containers:" -ForegroundColor Yellow
Write-Host ""
docker compose ps

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host ""

# Check Ollama
Write-Host "🤖 Ollama Service:" -ForegroundColor Yellow
try {
    $ollamaResponse = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 5
    Write-Host "   ✅ Status: Running" -ForegroundColor Green
    
    # Check models
    Write-Host "   📦 Downloaded Models:" -ForegroundColor Cyan
    docker exec ai-mentor-ollama ollama list 2>$null | ForEach-Object {
        if ($_ -match "llama3.2") {
            Write-Host "      ✅ $_" -ForegroundColor Green
        } elseif ($_ -and $_ -notmatch "NAME") {
            Write-Host "      📌 $_" -ForegroundColor White
        }
    }
} catch {
    Write-Host "   ❌ Status: Not responding" -ForegroundColor Red
    Write-Host "      Error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host ""

# Check Backend
Write-Host "⚙️  Backend API:" -ForegroundColor Yellow
try {
    $backendResponse = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 5
    Write-Host "   ✅ Status: Running" -ForegroundColor Green
    Write-Host "   📊 Details:" -ForegroundColor Cyan
    Write-Host "      Detector Available: $($backendResponse.detector_available)" -ForegroundColor White
    Write-Host "      RAG Data Ready: $($backendResponse.rag_data_ready)" -ForegroundColor White
    if ($backendResponse.model_error) {
        Write-Host "      ⚠️  Model Error: $($backendResponse.model_error)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "   ❌ Status: Not responding" -ForegroundColor Red
    Write-Host "      Error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host ""

# Check Frontend
Write-Host "🌐 Frontend:" -ForegroundColor Yellow
try {
    $frontendResponse = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 5
    if ($frontendResponse.StatusCode -eq 200) {
        Write-Host "   ✅ Status: Running" -ForegroundColor Green
        Write-Host "   🔗 URL: http://localhost:3000" -ForegroundColor Cyan
    }
} catch {
    Write-Host "   ❌ Status: Not responding" -ForegroundColor Red
    Write-Host "      Error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host ""

# Check data files
Write-Host "📁 Data Files:" -ForegroundColor Yellow

$chunksFile = "rag_module\data\processed\python_chunks.jsonl"
if (Test-Path $chunksFile) {
    $size = (Get-Item $chunksFile).Length / 1MB
    Write-Host "   ✅ RAG Chunks: Found ($([math]::Round($size, 2)) MB)" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  RAG Chunks: Not found" -ForegroundColor Yellow
}

$vectorStore = "rag_module\vectorstore\chroma_db"
if (Test-Path $vectorStore) {
    Write-Host "   ✅ Vector Store: Exists" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  Vector Store: Not found" -ForegroundColor Yellow
}

$modelDir = "ml_defect_detector\models\codebert_python"
if (Test-Path $modelDir) {
    Write-Host "   ✅ CodeBERT Model: Found" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  CodeBERT Model: Not found (using static analysis only)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host ""

# Resource usage
Write-Host "💻 Resource Usage:" -ForegroundColor Yellow
Write-Host ""
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
Write-Host ""

# Summary
Write-Host "📋 Summary:" -ForegroundColor Yellow

$allGood = $true

# Check each service
$services = @("ai-mentor-ollama", "ai-mentor-backend", "ai-mentor-frontend")
$runningServices = docker ps --format "{{.Names}}"

foreach ($service in $services) {
    if ($runningServices -contains $service) {
        Write-Host "   ✅ $service" -ForegroundColor Green
    } else {
        Write-Host "   ❌ $service (not running)" -ForegroundColor Red
        $allGood = $false
    }
}

Write-Host ""

if ($allGood) {
    Write-Host "✨ All systems operational! ✨" -ForegroundColor Green
    Write-Host ""
    Write-Host "🌐 Access: http://localhost:3000" -ForegroundColor Cyan
} else {
    Write-Host "⚠️  Some services are not running" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "💡 To start services:" -ForegroundColor Cyan
    Write-Host "   .\run.ps1" -ForegroundColor White
    Write-Host ""
    Write-Host "💡 To view logs:" -ForegroundColor Cyan
    Write-Host "   docker compose logs -f" -ForegroundColor White
}

Write-Host ""
