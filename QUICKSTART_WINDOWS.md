# 🚀 Quick Start Guide (Windows)

This guide will help you get the AI Programming Mentor up and running on Windows.

## Prerequisites

1. **Install Docker Desktop for Windows**
   - Download from: https://www.docker.com/products/docker-desktop
   - Install and restart your computer
   - Open Docker Desktop and ensure it's running (whale icon in system tray)

2. **Enable WSL 2** (if not already enabled)
   - Docker Desktop will prompt you to install WSL 2
   - Follow the instructions in Docker Desktop

## Step-by-Step Setup

### 1. Open PowerShell as Administrator

Right-click PowerShell and select "Run as Administrator"

### 2. Navigate to Project Directory

```powershell
cd D:\AI_Project\AI-Programming-Mentor-Avatar-task4-avatar-interface
```

### 3. Run Setup Script

```powershell
.\scripts\setup.ps1
```

This creates necessary directories and configuration files.

### 4. Start Ollama Service First

```powershell
docker compose up -d ollama
```

Wait about 30 seconds for Ollama to start.

### 5. Download the LLM Model

```powershell
docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
```

This will download ~2GB. Wait for it to complete.

### 6. Verify RAG Data

Ensure you have the RAG data file:
```
rag_module\data\processed\python_chunks.jsonl
```

If you don't have it, you need to prepare it first (see main README).

### 7. Build the Vector Store

```powershell
docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
```

This will create the ChromaDB vector store for RAG retrieval.

### 8. Build and Start All Services

```powershell
docker compose up --build
```

**First-time build will take 5-10 minutes** as it downloads dependencies.

You should see output like:
```
✔ Container ai-mentor-ollama     Running
✔ Container ai-mentor-backend    Started
✔ Container ai-mentor-frontend   Started
```

### 9. Access the Application

Open your browser and go to:
```
http://localhost:3000
```

You should see the AI Programming Mentor interface with a 3D avatar!

## 🎯 Testing the Application

1. **Test Voice System**
   - Click "Test Voice" button
   - You should hear "Hello! Voice test..."
   - If no sound, check Windows volume settings

2. **Analyze Code**
   - The default code has an error (missing `+=`)
   - Click "Analyze Code"
   - Wait 5-10 seconds for analysis
   - Avatar should speak the explanation
   - View detailed analysis and sources below

3. **Apply Fix**
   - Click "Apply Fix" to correct the error
   - Code will be automatically fixed
   - Re-analyze to verify

## 🛠️ Common Windows Commands

### View Running Containers
```powershell
docker compose ps
```

### View Logs
```powershell
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f ollama
```

### Stop Services
```powershell
docker compose down
```

### Restart Services
```powershell
docker compose restart
```

### Check Service Health
```powershell
# Backend health
curl http://localhost:8000/health

# Or open in browser:
# http://localhost:8000/health
```

### Clean Up Everything
```powershell
# Stop and remove containers
docker compose down

# Remove volumes too (WARNING: deletes models!)
docker compose down -v
```

## 🐛 Troubleshooting (Windows)

### Docker Desktop Not Starting

1. Ensure Virtualization is enabled in BIOS
2. Restart Docker Desktop
3. Check Windows Services - Docker Desktop Service should be running

### "Cannot connect to Docker daemon"

```powershell
# Start Docker Desktop application
# Wait until whale icon shows "Docker Desktop is running"
```

### Port Already in Use

```powershell
# Check what's using the port
netstat -ano | findstr :3000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F
```

### Ollama Model Download Fails

```powershell
# Check Ollama is running
docker compose ps ollama

# Check Ollama logs
docker compose logs ollama

# Try downloading again
docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
```

### Backend Can't Find Vector Store

```powershell
# Rebuild vector store
docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore

# Verify it exists
docker compose run --rm backend ls -la /app/rag_module/vectorstore/chroma_db
```

### Frontend Shows "Network Error"

1. Check backend is running: `docker compose ps backend`
2. Check backend health: `curl http://localhost:8000/health`
3. Check backend logs: `docker compose logs backend`
4. Restart backend: `docker compose restart backend`

### Out of Disk Space

Docker images can be large. Clean up:

```powershell
# Remove unused containers and images
docker system prune -a

# Remove unused volumes
docker volume prune
```

## 📊 Performance Tips (Windows)

1. **Allocate More Resources to Docker**
   - Open Docker Desktop
   - Settings → Resources
   - Increase Memory to 8GB (minimum) or 12GB (recommended)
   - Increase CPU cores to 4+

2. **Enable WSL 2 Integration**
   - Docker Desktop → Settings → General
   - Use WSL 2 based engine (should be checked)

3. **Exclude from Windows Defender**
   - Add Docker directories to Windows Defender exclusions
   - Significantly improves build speed

4. **Use CPU-Only Mode** (if no GPU)
   ```powershell
   docker compose -f docker-compose.cpu.yml up --build
   ```

## 🔄 Development Workflow (Windows)

### Edit and Test

1. Edit code in your favorite editor (VS Code recommended)
2. Changes are live-synced via Docker volumes
3. Backend auto-reloads on code changes
4. Frontend requires rebuild:
   ```powershell
   docker compose restart frontend
   ```

### View API Documentation

```
http://localhost:8000/docs
```

Interactive Swagger UI with all endpoints.

## 📝 Next Steps

- Read the full README.md for detailed documentation
- Check the API docs at http://localhost:8000/docs
- Modify the code and experiment
- Train your own CodeBERT model (see ml_defect_detector/README.md)

## 💡 Tips

- Keep Docker Desktop running whenever you work on the project
- Use `docker compose down` to stop services when done (saves resources)
- Use `docker compose logs -f backend` to debug backend issues
- Press `Ctrl+C` in PowerShell to stop services running in foreground

## 🆘 Still Having Issues?

1. Check Docker Desktop is running and healthy
2. Restart Docker Desktop
3. Run `docker compose down -v` and start fresh
4. Check the main README.md troubleshooting section
5. Review logs with `docker compose logs -f`

---

**Happy Coding! 🎉**
