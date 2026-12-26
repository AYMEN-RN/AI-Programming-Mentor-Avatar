# 🚀 CMD Instructions (Windows Command Prompt)

## ✨ EASIEST METHOD - One Command

Open **Command Prompt** and run:

```cmd
run.bat
```

**That's it!** This will:
- ✅ Check Docker installation
- ✅ Create directories
- ✅ Start Ollama
- ✅ Download llama3.2 model
- ✅ Build vector store
- ✅ Start all services
- ✅ Open browser automatically

---

## 📋 Manual Method

### Step 1: Setup
```cmd
setup.bat
```

### Step 2: Start Ollama
```cmd
docker compose up -d ollama
```

### Step 3: Download Model
```cmd
docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
```

### Step 4: Build Vector Store (if you have RAG data)
```cmd
docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
```

### Step 5: Start All Services
```cmd
docker compose up --build
```

### Step 6: Open Browser
```cmd
start http://localhost:3000
```

---

## 🔍 Check System Health

```cmd
check-health.bat
```

Shows complete system status and diagnostics.

---

## 🛠️ Common Commands

### View Container Status
```cmd
docker compose ps
```

### View Logs
```cmd
REM All services
docker compose logs -f

REM Backend only
docker compose logs -f backend

REM Frontend only
docker compose logs -f frontend

REM Ollama only
docker compose logs -f ollama
```

### Stop Services
```cmd
docker compose down
```

### Restart Services
```cmd
REM Restart all
docker compose restart

REM Restart one service
docker compose restart backend
```

### Check Service Health
```cmd
REM Backend health
curl http://localhost:8000/health

REM Or open in browser
start http://localhost:8000/health
```

### Shell Access
```cmd
REM Backend container
docker compose exec backend bash

REM Frontend container
docker compose exec frontend sh
```

### List Ollama Models
```cmd
docker exec ai-mentor-ollama ollama list
```

### Clean Up
```cmd
REM Stop and remove containers
docker compose down

REM Also remove volumes (WARNING: deletes data!)
docker compose down -v

REM Remove everything including images
docker compose down -v --rmi all
```

---

## 🌐 Service URLs

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost:3000 |
| **Backend** | http://localhost:8000 |
| **API Docs** | http://localhost:8000/docs |
| **Health Check** | http://localhost:8000/health |

---

## 📊 Available Batch Files

| File | Purpose |
|------|---------|
| **run.bat** | ⭐ One-click launcher (automated setup) |
| **setup.bat** | Initial setup only |
| **check-health.bat** | Health diagnostics |

---

## 🎮 Using the Application

1. Run `run.bat` and wait for it to complete
2. Browser opens to http://localhost:3000
3. Click "Analyze Code" to test
4. Avatar will speak the explanation
5. View results with cited sources

---

## 🐛 Troubleshooting

### Docker Not Found
```cmd
REM Check if Docker is installed
docker --version

REM If not found, install Docker Desktop:
REM https://www.docker.com/products/docker-desktop
```

### Docker Not Running
```cmd
REM Start Docker Desktop from Start Menu
REM Wait until whale icon shows in system tray
REM Then try again
```

### Port Already in Use
```cmd
REM Find process using port 3000
netstat -ano | findstr :3000

REM Kill the process (replace PID with actual number)
taskkill /PID <PID> /F

REM Or change port in docker-compose.yml
```

### Backend Not Responding
```cmd
REM Check logs
docker compose logs backend

REM Restart backend
docker compose restart backend

REM Check if container is running
docker compose ps
```

### Ollama Model Not Found
```cmd
REM Check downloaded models
docker exec ai-mentor-ollama ollama list

REM Download if missing
docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
```

### Frontend Shows 502 Error
```cmd
REM Wait 1-2 minutes for backend to fully start
REM Then refresh browser

REM Check backend health
curl http://localhost:8000/health

REM View backend logs
docker compose logs backend
```

---

## 📝 Quick Reference

```cmd
REM ONE-CLICK START
run.bat

REM CHECK HEALTH
check-health.bat

REM VIEW LOGS
docker compose logs -f

REM STOP
docker compose down

REM RESTART
docker compose restart

REM CHECK STATUS
docker compose ps
```

---

## ✅ Success Indicators

You'll know it's working when:

1. ✅ `docker compose ps` shows 3 containers "Up"
2. ✅ http://localhost:3000 loads the interface
3. ✅ Clicking "Analyze Code" returns results
4. ✅ Avatar speaks with text-to-speech
5. ✅ Analysis shows with cited sources

---

## 🎯 All Files Summary

**For CMD Users:**
- `run.bat` - Main launcher ⭐
- `setup.bat` - Setup only
- `check-health.bat` - Health check

**For PowerShell Users:**
- `run.ps1` - Main launcher (use from cmd: `powershell -File run.ps1`)
- `check-health.ps1` - Health check

**Docker Files:**
- `docker-compose.yml` - Main orchestration
- `docker-compose.cpu.yml` - CPU-only version

---

## 💡 Tips

1. **Always use `run.bat` for first-time setup** - it handles everything
2. **Use `check-health.bat` to diagnose issues** - shows complete status
3. **Keep Docker Desktop running** while working on the project
4. **Use `docker compose down` to stop** when done (saves resources)
5. **Check logs if something fails**: `docker compose logs -f`

---

## 📞 Need Help?

1. Run `check-health.bat` for diagnostics
2. Check logs: `docker compose logs -f`
3. Review README.md for detailed docs
4. Check QUICKSTART_WINDOWS.md for tips

---

**🎉 That's it! Enjoy your AI Programming Mentor! 🎉**
