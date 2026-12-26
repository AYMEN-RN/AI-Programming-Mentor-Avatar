# ⚡ QUICK START - AI Programming Mentor

## 🎯 Ready in 3 Steps

### **Step 1: Install Prerequisites** (One-time only)

#### Install Ollama:
1. Download from: https://ollama.ai/
2. Run installer
3. Open terminal and test: `ollama --version`

#### Install Docker Desktop:
1. Download from: https://www.docker.com/products/docker-desktop
2. Run installer
3. **Restart computer**
4. Open Docker Desktop
5. Wait for "Docker Desktop is running" status

---

### **Step 2: Start Services**

#### Terminal 1 - Start Ollama:
```cmd
ollama serve
```
Leave this running!

#### Terminal 2 - Download Model & Start Docker:
```cmd
cd D:\AI_Project\AI-Programming-Mentor-Avatar-task4-avatar-interface

ollama pull llama3.2:1b

docker compose up --build
```

---

### **Step 3: Open & Test**

**Wait for this message:**
```
ai-mentor-backend | INFO: Application startup complete.
```

**Then open browser:**
```
http://localhost:3000
```

**Test the app:**
1. Click "Analyze Code" button
2. Wait 5-10 seconds
3. Avatar speaks the explanation
4. View results with sources

---

## ⏱️ Timing

| Run Type | Duration | Why |
|----------|----------|-----|
| **First time** | 15-20 min | Downloads docs, builds models, creates vector store |
| **Next times** | 30 sec | Everything cached, just starts services |

---

## 📊 What You Get

```
http://localhost:3000      →  3D Avatar Interface
http://localhost:8000      →  Backend API
http://localhost:8000/docs →  Interactive API Docs
```

---

## 🛠️ Daily Workflow

**Morning:**
```cmd
# Terminal 1
ollama serve

# Terminal 2
docker compose up -d
```

**Work on code...**

**Evening:**
```cmd
docker compose down
```

---

## 🐛 Quick Fixes

### Ollama not responding:
```cmd
ollama serve
ollama pull llama3.2:1b
```

### Port already used:
```cmd
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

### Docker not running:
```
Open Docker Desktop from Start Menu
Wait for "running" status
```

### Backend won't start:
```cmd
docker compose down -v
docker compose up --build
```

---

## 📋 Useful Commands

```cmd
docker compose ps              # Check status
docker compose logs -f         # View logs
docker compose restart         # Restart all
docker compose down            # Stop all
curl http://localhost:8000/health  # Check health
```

---

## ✅ Success Checklist

- [ ] Docker Desktop shows "running"
- [ ] `ollama serve` is running in terminal
- [ ] `ollama list` shows llama3.2:1b
- [ ] `docker compose ps` shows 2 containers "Up (healthy)"
- [ ] http://localhost:3000 loads the interface
- [ ] Clicking "Analyze Code" returns results
- [ ] Avatar speaks with voice

---

## 🎓 What It Does

1. **You write code** → Frontend
2. **Click Analyze** → Backend API
3. **ML Detection** → CodeBERT finds bugs
4. **RAG Retrieval** → Searches Python docs
5. **LLM Generation** → Ollama explains the issue
6. **Avatar speaks** → You learn!

---

## 📚 More Help

- **DOCKER_RUN_GUIDE.md** - Detailed Docker instructions
- **README.md** - Complete documentation  
- **CMD_INSTRUCTIONS.md** - All CMD commands
- **Troubleshooting** - See DOCKER_RUN_GUIDE.md

---

## 🎉 That's It!

**Just remember:**
1. Start Ollama: `ollama serve`
2. Start Docker: `docker compose up --build`
3. Open: http://localhost:3000

**First run takes 15-20 minutes. After that: 30 seconds!** 🚀
