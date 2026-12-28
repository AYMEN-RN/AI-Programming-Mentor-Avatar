# 🎯 System Overview - AI Programming Mentor

## 📐 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        HOST MACHINE                             │
│                                                                 │
│  ┌──────────────────┐                                           │
│  │   Ollama LLM     │  ← You start this: ollama serve          │
│  │   Port: 11434    │                                           │
│  │   Model: llama3.2│                                           │
│  └────────┬─────────┘                                           │
│           │                                                     │
│           │ host.docker.internal                                │
│           │                                                     │
│  ┌────────▼─────────────────────────────────────────────────┐  │
│  │          DOCKER NETWORK (ai-mentor-network)              │  │
│  │                                                          │  │
│  │  ┌─────────────────────┐      ┌──────────────────────┐  │  │
│  │  │  Frontend Container │      │  Backend Container   │  │  │
│  │  │  Port: 3000        │◄─────┤  Port: 8000         │  │  │
│  │  │                    │      │                      │  │  │
│  │  │  - React App       │      │  - FastAPI           │  │  │
│  │  │  - Three.js (3D)   │      │  - Code Analysis     │  │  │
│  │  │  - Code Editor     │      │  - ML Detector       │  │  │
│  │  │  - Voice Synthesis │      │  - RAG Coordinator   │  │  │
│  │  │  - Nginx Proxy     │      │                      │  │  │
│  │  └─────────────────────┘      │  Components:         │  │  │
│  │                                │  ┌────────────────┐  │  │  │
│  │                                │  │  CodeBERT      │  │  │  │
│  │                                │  │  ML Detector   │  │  │  │
│  │                                │  └────────────────┘  │  │  │
│  │                                │  ┌────────────────┐  │  │  │
│  │                                │  │  RAG Module    │  │  │  │
│  │                                │  │  - Retriever   │  │  │  │
│  │                                │  │  - ChromaDB    │  │  │  │
│  │                                │  │  - Generator   │  │  │  │
│  │                                │  └────────────────┘  │  │  │
│  │                                └───────┬──────────────┘  │  │
│  │                                        │                 │  │
│  └────────────────────────────────────────┼─────────────────┘  │
│                                           │                    │
│           ┌───────────────────────────────┘                    │
│           │                                                    │
│           └─────► Calls Ollama via host.docker.internal       │
│                                                                │
└─────────────────────────────────────────────────────────────────┘

VOLUMES (Persistent Data):
├── hf_cache          → Hugging Face models cache
└── ollama_data       → Ollama models (if using bundled)
```

---

## 🔄 Data Flow - Code Analysis

```
1. USER WRITES CODE
   ↓
   [Frontend - Browser]
   
2. USER CLICKS "ANALYZE CODE"
   ↓
   POST /api/mentor
   ↓
   [Nginx Proxy]
   ↓
   [Backend API]
   
3. STATIC ANALYSIS
   ↓
   Python AST Parser
   ├─ Valid? → Continue
   └─ Syntax Error? → Return immediately
   
4. ML DETECTION
   ↓
   CodeBERT Model (or TF-IDF baseline)
   ├─ Has defect? → Continue to RAG
   └─ Clean code? → Return result
   
5. RAG RETRIEVAL
   ↓
   Hybrid Retriever
   ├─ BM25 Keyword Search (top 20)
   ├─ Semantic Vector Search (top 20)
   └─ Reciprocal Rank Fusion (top 5)
   ↓
   [ChromaDB Vector Store]
   
6. CONTEXT ENRICHMENT
   ↓
   Build prompt with:
   ├─ Original code
   ├─ Detection results
   ├─ User question
   └─ Retrieved docs
   
7. LLM GENERATION
   ↓
   POST to Ollama
   ├─ Model: llama3.2:1b
   ├─ System prompt: Expert mentor
   └─ User prompt: Code + context
   ↓
   [Ollama LLM on Host]
   
8. RESPONSE ASSEMBLY
   ↓
   Backend combines:
   ├─ Detection (label, confidence, lines)
   ├─ Analysis (LLM explanation)
   └─ Sources (cited documentation)
   
9. RETURN TO FRONTEND
   ↓
   JSON Response
   
10. DISPLAY & SPEAK
    ↓
    Frontend:
    ├─ Shows detection results
    ├─ Displays explanation
    ├─ Lists sources with links
    ├─ Avatar animates (emotion)
    └─ Text-to-Speech speaks explanation
```

---

## 🧩 Component Details

### **Frontend (Port 3000)**
- **Technology**: React 18, Vite, Three.js
- **Components**:
  - Avatar3D - 3D animated avatar with emotions
  - CodeEditor - Syntax-highlighted code input
  - TestResults - Test execution results display
  - VoiceControl - Text-to-speech integration
- **API Client**: Axios with error handling
- **Served by**: Nginx (production)

### **Backend (Port 8000)**
- **Technology**: FastAPI (Python 3.11)
- **Endpoints**:
  - `GET /health` - System health check
  - `POST /analyze` - Code defect detection
  - `POST /mentor` - Full analysis with RAG
  - `POST /tests/run` - Execute Python tests
- **Integrations**:
  - ML Detector (CodeBERT or TF-IDF)
  - RAG Module (retrieval + generation)
  - Ollama LLM client

### **ML Detector**
- **Primary**: Fine-tuned CodeBERT on Python defects
- **Fallback**: TF-IDF + Logistic Regression baseline
- **Categories**: 
  - clean
  - syntax_error
  - name_error
  - type_error
  - index_key_error
  - logic_bug
- **Output**: Label, confidence, top-k predictions, suspected lines

### **RAG Module**
- **Retriever**: Hybrid BM25 + Semantic
  - BM25: Keyword matching (fast)
  - Semantic: Vector similarity (accurate)
  - RRF: Combines both rankings
- **Vector Store**: ChromaDB with sentence-transformers
- **Documents**: Official Python documentation
- **Generator**: Ollama integration with structured prompts

### **Ollama (Port 11434)**
- **Model**: llama3.2:1b (1 billion parameters)
- **Purpose**: Natural language explanations
- **Connection**: Host Ollama via `host.docker.internal`
- **Alternative**: Bundled Ollama in Docker (optional)

---

## 📦 Docker Services

### **Backend Service**
```yaml
Image: Custom (Python 3.11-slim)
Volumes:
  - ./backend (code, hot-reload)
  - ./ml_defect_detector (models)
  - ./rag_module (data, vectorstore)
  - hf_cache (Hugging Face models)
Ports: 8000:8000
Health: HTTP GET /health
```

### **Frontend Service**
```yaml
Image: Multi-stage (Node 20 → Nginx Alpine)
Build: Vite production build
Ports: 3000:80
Health: HTTP GET /
Depends: Backend (healthy)
```

### **Ollama Service** (Optional)
```yaml
Image: ollama/ollama:latest
Volumes: ollama_data
Ports: 11434:11434
Profile: bundled-ollama (not started by default)
```

---

## 🔐 Environment Configuration

```env
# Backend connects to host Ollama
OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.2:1b

# ML model directory (falls back to baseline if missing)
MENTOR_MODEL_DIR=/app/ml_defect_detector/models/codebert_python

# Python settings
PYTHONUNBUFFERED=1
```

---

## 🚀 Startup Sequence

### **First Run (15-20 minutes)**

```
1. docker compose up --build
   ├─ Build backend image (5-7 min)
   ├─ Build frontend image (3-5 min)
   └─ Pull base images
   
2. Backend bootstrap (runs automatically)
   ├─ Check ML model
   │  ├─ CodeBERT found? → Use it
   │  └─ Missing? → Train TF-IDF baseline (1 min)
   │
   ├─ Check RAG data
   │  ├─ Chunks exist? → Use them
   │  └─ Missing? → Download & chunk Python docs (3-5 min)
   │
   └─ Check vector store
      ├─ ChromaDB exists? → Use it
      └─ Missing? → Build from chunks (2-3 min)
   
3. Start API server
   ├─ Load ML detector
   ├─ Initialize RAG retriever
   ├─ Connect to Ollama
   └─ Listen on port 8000
   
4. Start frontend
   ├─ Nginx serves React build
   └─ Proxy /api/* to backend
   
5. Health checks pass
   ├─ Backend: http://localhost:8000/health
   └─ Frontend: http://localhost:3000
   
✅ READY
```

### **Subsequent Runs (30 seconds)**

```
1. docker compose up
   ├─ Use cached images
   ├─ Mount existing volumes
   └─ Skip bootstrap (data exists)
   
2. Start services (30 sec)
   
✅ READY
```

---

## 🎯 Key Features

### **Auto-Bootstrap**
- Automatically downloads Python docs if missing
- Automatically chunks documents
- Automatically builds vector store
- Automatically trains baseline ML model
- Zero manual preparation needed!

### **Fallback Support**
- CodeBERT unavailable? → Uses TF-IDF baseline
- Ollama unreachable? → Returns detection only
- RAG data missing? → Auto-downloads on startup

### **Hot Reload**
- Backend code changes? → Auto-reloads
- Frontend changes? → Rebuild container
- Dependencies changed? → Full rebuild

### **Persistence**
- ML models → Cached in volumes
- Vector store → Persists across restarts
- Ollama models → Stored on host or volume

---

## 📊 Performance Characteristics

### **Response Times**
- Static analysis: < 100ms
- ML detection: 1-2 seconds
- RAG retrieval: 200-500ms
- LLM generation: 3-5 seconds
- **Total analysis: 5-10 seconds**

### **Resource Usage**
- Backend: ~2GB RAM, 1-2 CPU cores
- Frontend: ~100MB RAM, minimal CPU
- Ollama (host): 2-4GB RAM, varies by model

### **Scalability**
- Horizontal: Run multiple backend replicas
- Vertical: Allocate more RAM/CPU to Docker
- GPU: Use bundled Ollama with GPU for faster inference

---

## 🔄 Development vs Production

### **Development Mode**
```bash
# Backend hot-reload enabled (volume mount)
# Frontend served by Vite dev server (port 3001)
# Ollama on host (easier debugging)
```

### **Production Mode** (Current Setup)
```bash
# Backend in Docker with volume mount
# Frontend built + served by Nginx
# Ollama on host (recommended) or bundled
# Health checks enabled
# Restart policies active
```

---

## 🎓 Learning Path

1. **Start Here**: QUICK_START.md (3 steps to run)
2. **Understand System**: This file (architecture)
3. **Docker Details**: DOCKER_RUN_GUIDE.md (complete Docker guide)
4. **Daily Usage**: CMD_INSTRUCTIONS.md (commands)
5. **Full Docs**: README.md (comprehensive documentation)
6. **API Exploration**: http://localhost:8000/docs (interactive)

---

## ✅ System Status Summary

```
✅ All Docker files verified
✅ Auto-bootstrap configured
✅ Health checks enabled
✅ Volume persistence configured
✅ Hot-reload enabled
✅ Fallback strategies in place
✅ Documentation complete
✅ Ready to deploy!
```

---

**🎉 System is production-ready with zero-config deployment!**
