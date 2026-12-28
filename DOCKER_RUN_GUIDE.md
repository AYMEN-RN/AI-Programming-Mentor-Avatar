# 🐳 Docker Run Guide - AI Programming Mentor

## ✅ System Status: READY FOR DOCKER

All files have been verified and the application is properly configured for Docker deployment.

---

## 🎯 **HOW TO RUN (Step-by-Step)**

### **Prerequisites**

1. **Docker Desktop** must be installed and running
   - Download: https://www.docker.com/products/docker-desktop
   - After installing, **start Docker Desktop**
   - Wait for the whale icon 🐳 in system tray
   - Status should show "Docker Desktop is running"

2. **Ollama** must be running on your host machine
   - Install from: https://ollama.ai/
   - Start Ollama: `ollama serve`
   - Download model: `ollama pull llama3.2:1b`

---

## 🚀 **OPTION 1: Quick Start (Recommended)**

### **Step 1: Start Ollama on Your Host**

Open a terminal/CMD and run:

```cmd
ollama serve
```

Keep this terminal open. In a **new terminal**, download the model:

```cmd
ollama pull llama3.2:1b
```

### **Step 2: Navigate to Project**

```cmd
cd D:\AI_Project\AI-Programming-Mentor-Avatar-task4-avatar-interface
```

### **Step 3: Start the Application**

```cmd
docker compose up --build
```

**First time:** Takes 10-15 minutes (downloads dependencies, auto-bootstraps ML model and RAG data)

**What happens automatically:**
- ✅ Builds backend container with all dependencies
- ✅ Builds frontend container
- ✅ Auto-downloads Python docs for RAG (if missing)
- ✅ Auto-trains baseline ML model (if CodeBERT unavailable)
- ✅ Auto-builds vector store
- ✅ Starts all services

### **Step 4: Access the Application**

Once you see:
```
ai-mentor-backend   | INFO:     Application startup complete.
ai-mentor-frontend  | /docker-entrypoint.sh: Configuration complete; ready for start up
```

Open your browser:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## 🚀 **OPTION 2: Use Bundled Ollama (Alternative)**

If you don't want to install Ollama separately, use the bundled version:

```cmd
docker compose --profile bundled-ollama up --build -d
```

Then download the model inside the container:

```cmd
docker exec -it ai-mentor-ollama ollama pull llama3.2:1b
```

**Note:** This requires more resources and GPU setup for optimal performance.

---

## 🎮 **Using the Application**

### **1. Test the Interface**

The default code has an intentional bug for demonstration:

```python
def calculate_sum(numbers):
    total = 0
    for num in numbers:
        total + num  # Bug: Missing +=
    return total
```

### **2. Click "Analyze Code"**

- Wait 5-10 seconds for analysis
- Avatar speaks the explanation
- View detailed results with cited sources

### **3. Click "Apply Fix"**

- Code automatically corrects to `total += num`
- Re-analyze to verify

### **4. Test Voice**

Click "Test Voice" to verify text-to-speech is working.

---

## 🛠️ **Common Commands**

### **Start Services (Foreground)**
```cmd
docker compose up
```
See logs in real-time, press `Ctrl+C` to stop.

### **Start Services (Background)**
```cmd
docker compose up -d
```
Runs in background.

### **View Logs**
```cmd
# All services
docker compose logs -f

# Backend only
docker compose logs -f backend

# Frontend only
docker compose logs -f frontend
```

### **Stop Services**
```cmd
docker compose down
```

### **Restart Services**
```cmd
docker compose restart
```

### **Rebuild Everything**
```cmd
docker compose down
docker compose up --build
```

### **Check Status**
```cmd
docker compose ps
```

### **Check Health**
```cmd
# Backend health endpoint
curl http://localhost:8000/health

# Or open in browser
start http://localhost:8000/health
```

---

## 📊 **Service Architecture**

```
┌─────────────────────────────────────────────────┐
│  Your Computer (Host)                           │
│                                                 │
│  ┌────────────────┐                             │
│  │  Ollama LLM    │ ← Running on host          │
│  │  :11434        │    (ollama serve)          │
│  └────────┬───────┘                             │
│           │                                     │
│  ┌────────▼────────────────────────────────┐   │
│  │  Docker Network (ai-mentor-network)     │   │
│  │                                          │   │
│  │  ┌──────────────┐    ┌──────────────┐  │   │
│  │  │  Frontend    │◄───│   Backend    │  │   │
│  │  │  (Nginx)     │    │   (FastAPI)  │  │   │
│  │  │  Port 3000   │    │   Port 8000  │  │   │
│  │  └──────────────┘    └──────┬───────┘  │   │
│  │                              │          │   │
│  │                     ┌────────▼────────┐ │   │
│  │                     │  ML + RAG       │ │   │
│  │                     │  - CodeBERT     │ │   │
│  │                     │  - ChromaDB     │ │   │
│  │                     └─────────────────┘ │   │
│  └──────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

Backend connects to host Ollama via `host.docker.internal:11434`

---

## 🔧 **Configuration**

### **Environment Variables** (in `.env`)

```env
# Backend
PYTHONUNBUFFERED=1
MENTOR_MODEL_DIR=/app/ml_defect_detector/models/codebert_python
OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.2:1b

# Frontend (for local dev)
VITE_API_URL=http://localhost:8000
```

### **Ports**

| Service | Port | URL |
|---------|------|-----|
| Frontend | 3000 | http://localhost:3000 |
| Backend | 8000 | http://localhost:8000 |
| Host Ollama | 11434 | http://localhost:11434 |

---

## 🤖 **Auto-Bootstrap Features**

The backend automatically handles missing components on first start:

✅ **ML Model**: If CodeBERT is missing, trains a TF-IDF baseline  
✅ **RAG Data**: Downloads official Python docs if missing  
✅ **Vector Store**: Builds ChromaDB from docs automatically  

**You don't need to manually prepare anything!**

---

## 📈 **Expected Timeline**

### **First Run** (with auto-bootstrap):
```
✓ Build backend image      →  5-7 minutes
✓ Build frontend image     →  3-5 minutes
✓ Download Python docs     →  2-3 minutes
✓ Chunk documents          →  1 minute
✓ Build vector store       →  2-3 minutes
✓ Train baseline model     →  1 minute
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOTAL:                       15-20 minutes
```

### **Subsequent Runs**:
```
✓ Start services           →  30 seconds
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOTAL:                       30 seconds
```

---

## ✅ **Verification Checklist**

After starting, verify everything works:

### **1. Check Containers**
```cmd
docker compose ps
```

Should show:
```
NAME                    STATUS          PORTS
ai-mentor-backend       Up (healthy)    0.0.0.0:8000->8000/tcp
ai-mentor-frontend      Up (healthy)    0.0.0.0:3000->80/tcp
```

### **2. Check Backend Health**
```cmd
curl http://localhost:8000/health
```

Should return:
```json
{
  "status": "ok",
  "detector_available": true,
  "model_error": null,
  "rag_data_ready": true
}
```

### **3. Test Frontend**

Open http://localhost:3000 - should see the 3D avatar interface

### **4. Test Analysis**

- Click "Analyze Code"
- Wait 5-10 seconds
- Should see results with explanation and sources

---

## 🐛 **Troubleshooting**

### **Issue: "Cannot connect to Docker daemon"**

**Solution:**
```cmd
# Start Docker Desktop from Start Menu
# Wait for "Docker Desktop is running" status
# Try again
```

### **Issue: "Port 3000 already in use"**

**Solution:**
```cmd
# Find process using port
netstat -ano | findstr :3000

# Kill it
taskkill /PID <PID> /F

# Or change port in docker-compose.yml
```

### **Issue: Backend shows "Ollama not responding"**

**Solution:**
```cmd
# Make sure Ollama is running on host
ollama serve

# Check if model is downloaded
ollama list

# Download if missing
ollama pull llama3.2:1b
```

### **Issue: Backend fails to start**

**Solution:**
```cmd
# Check logs
docker compose logs backend

# Common fix: remove volumes and restart
docker compose down -v
docker compose up --build
```

### **Issue: Frontend shows 502 Bad Gateway**

**Solution:**
- Wait 1-2 minutes for backend to fully start
- Check backend: `curl http://localhost:8000/health`
- Restart backend: `docker compose restart backend`

### **Issue: Bootstrap taking too long**

**Solution:**
```cmd
# Watch what's happening
docker compose logs -f backend

# Bootstrap stages:
# 1. ML baseline training
# 2. Downloading Python docs
# 3. Chunking docs
# 4. Building vector store
# This is normal for first run!
```

---

## 🔄 **Development Workflow**

### **Daily Usage**

```cmd
# Morning: Start services
docker compose up -d

# ... work on code ...

# Evening: Stop services
docker compose down
```

### **Making Changes**

**Backend code changes:**
- Edit Python files
- Changes auto-reload (volume mounted)
- No rebuild needed

**Frontend code changes:**
- Edit React files
- Rebuild frontend: `docker compose up --build frontend`

**Dependency changes:**
- Full rebuild: `docker compose up --build`

---

## 📚 **Additional Resources**

| File | Description |
|------|-------------|
| **README.md** | Complete documentation |
| **CMD_INSTRUCTIONS.md** | CMD-specific commands |
| **QUICKSTART_WINDOWS.md** | Windows quick start |
| **API Docs** | http://localhost:8000/docs |

---

## 🎯 **Quick Start Summary**

```cmd
# 1. Start Ollama on host
ollama serve
# (new terminal)
ollama pull llama3.2:1b

# 2. Navigate to project
cd D:\AI_Project\AI-Programming-Mentor-Avatar-task4-avatar-interface

# 3. Start Docker services
docker compose up --build

# 4. Wait 15-20 minutes (first time)

# 5. Open browser
start http://localhost:3000

# 6. Test "Analyze Code"
```

---

## ✨ **What Makes This Special**

✅ **Zero Manual Setup** - Everything auto-bootstraps  
✅ **Offline Capable** - Downloads docs once, works offline after  
✅ **Fallback Support** - Uses baseline model if CodeBERT unavailable  
✅ **Health Monitoring** - All services have health checks  
✅ **Volume Persistence** - Models and data persist across restarts  
✅ **Hot Reload** - Backend code changes apply immediately  

---

**🎉 Your AI Programming Mentor is Docker-ready!**

**Just run: `docker compose up --build`**
