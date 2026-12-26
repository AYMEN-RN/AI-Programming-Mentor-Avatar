# AI Programming Mentor - Interactive 3D Avatar System

An intelligent programming mentor system that combines machine learning code defect detection, RAG-based explanations, and an interactive 3D avatar interface.

## 🌟 Features

- **🤖 ML-Powered Code Analysis**: Fine-tuned CodeBERT model detects Python code defects
- **📚 RAG-Enhanced Explanations**: Retrieval-Augmented Generation with hybrid BM25 + semantic search
- **🎭 3D Avatar Interface**: Interactive Three.js avatar with emotions and gestures
- **🔊 Voice Synthesis**: Text-to-speech explanations for better learning experience
- **🐳 Fully Dockerized**: Complete containerized deployment with Docker Compose

## 🏗️ Architecture

```
┌─────────────────┐
│   Frontend      │  React + Vite + Three.js
│   (Port 3000)   │  3D Avatar Interface
└────────┬────────┘
         │ HTTP/REST
┌────────▼────────┐
│   Backend API   │  FastAPI
│   (Port 8000)   │  Code Analysis + Test Runner
└────┬────────┬───┘
     │        │
     │        │
┌────▼────┐  ┌▼──────────────┐
│ CodeBERT│  │  RAG Module   │
│ Detector│  │  - Retriever  │
│         │  │  - Generator  │
└─────────┘  └───────┬───────┘
                     │
             ┌───────▼───────┐
             │    Ollama     │
             │ llama3.2:latest│
             │  (Port 11434) │
             └───────────────┘
```

## 📋 Prerequisites

- **Docker Desktop** (with Docker Compose)
- **Git**
- **8GB+ RAM** (16GB recommended for optimal ML model performance)
- **GPU** (optional but recommended for faster inference)

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd AI-Programming-Mentor-Avatar-task4-avatar-interface
```

### 2. Run Setup Script

**Windows (PowerShell):**
```powershell
.\scripts\setup.ps1
```

**Linux/Mac:**
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### 3. Start Ollama and Download LLM Model

```bash
# Start Ollama service
docker compose up -d ollama

# Wait for it to be healthy, then download the model
docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
```

### 4. Prepare RAG Data

You need to have the RAG data ready:

```bash
# Ensure these files exist:
# - rag_module/data/processed/python_chunks.jsonl (chunked documentation)
```

If you don't have the chunks file, you can create it using the RAG ingestion pipeline:

```bash
# Run the chunking process (if you have raw docs)
docker compose run --rm backend python -m rag_module.ingestion.chunk_docs
```

### 5. Build Vector Store

```bash
docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
```

### 6. Start All Services

```bash
docker compose up --build
```

This will start:
- **Ollama** on `http://localhost:11434`
- **Backend API** on `http://localhost:8000`
- **Frontend** on `http://localhost:3000`

### 7. Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

## 🔧 Development Mode

For development with hot-reload:

### Backend Development
```bash
# Start only dependencies
docker compose up -d ollama

# Run backend locally
cd backend
pip install -r requirements.txt
pip install -r ../ml_defect_detector/requirements.txt
pip install -r ../rag_module/requirements.txt
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
# Install dependencies
npm install

# Run development server
npm run dev
```

The frontend will be available at `http://localhost:3001` with Vite hot-reload.

## 📁 Project Structure

```
.
├── backend/                    # FastAPI backend
│   ├── main.py                # API endpoints
│   ├── services.py            # ML/RAG integration
│   ├── schemas.py             # Pydantic models
│   └── Dockerfile             # Backend container
│
├── frontend/                   # React frontend (build artifacts)
│   ├── Dockerfile             # Frontend container
│   └── nginx.conf             # Nginx configuration
│
├── src/                        # Frontend source code
│   ├── components/            # React components
│   │   ├── Avatar3D/         # 3D avatar
│   │   ├── CodeEditor/       # Code editor
│   │   ├── TestResults/      # Test results display
│   │   └── VoiceSystem/      # Voice synthesis
│   ├── services/              # API client
│   │   └── api.js            # Backend integration
│   ├── App.jsx               # Main app component
│   └── main.jsx              # Entry point
│
├── ml_defect_detector/         # CodeBERT defect detector
│   ├── src/                   # ML training/inference code
│   ├── data/processed/        # Training data
│   └── models/                # Trained models (mounted volume)
│
├── rag_module/                 # RAG system
│   ├── ingestion/             # Document processing
│   ├── embeddings/            # Vector store builder
│   ├── retrieval/             # Hybrid retriever
│   ├── generation/            # LLM generator
│   ├── data/processed/        # Chunked documents
│   └── vectorstore/           # ChromaDB (mounted volume)
│
├── docker-compose.yml          # Service orchestration
└── scripts/                    # Setup scripts
    ├── setup.sh               # Linux/Mac setup
    └── setup.ps1              # Windows setup
```

## 🧪 Testing

### Backend Tests
```bash
# Run all backend tests
docker compose run --rm backend pytest backend/tests/

# Run specific test
docker compose run --rm backend pytest backend/tests/test_services.py -v
```

### Frontend Tests
```bash
npm test
```

## 📊 API Documentation

Once the backend is running, access the interactive API docs:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

#### `POST /analyze`
Analyze Python code for defects.

**Request:**
```json
{
  "code": "def example():\n    return x",
  "explain_lines": true,
  "top_k": 3
}
```

**Response:**
```json
{
  "has_defect": true,
  "predicted_label": "name_error",
  "confidence": 0.95,
  "suspected_lines": [2],
  "static_analysis": {...}
}
```

#### `POST /mentor`
Get AI mentor explanation with RAG.

**Request:**
```json
{
  "code": "def example():\n    return x",
  "question": "What's wrong with this code?",
  "explain_lines": true,
  "top_k": 3,
  "top_k_docs": 5
}
```

**Response:**
```json
{
  "detection": {...},
  "analysis": {
    "answer": "The issue is a NameError..."
  },
  "sources": [
    {
      "id": "Source 1",
      "title": "Python Variables",
      "url": "https://..."
    }
  ]
}
```

## 🎨 Using the Interface

1. **Write/Paste Code**: Enter Python code in the editor
2. **Analyze**: Click "Analyze Code" to detect defects
3. **Listen**: The avatar will explain the issue with voice
4. **View Sources**: See referenced Python documentation
5. **Apply Fix**: Click "Apply Fix" to correct simple errors
6. **Re-analyze**: Verify the fix works

## 🔧 Configuration

### Environment Variables

Create a `.env` file (or copy from `.env.example`):

```env
# Backend
PYTHONUNBUFFERED=1
MENTOR_MODEL_DIR=/app/ml_defect_detector/models/codebert_python
OLLAMA_HOST=http://ollama:11434

# Frontend (for local dev)
VITE_API_URL=http://localhost:8000
```

### Docker Compose Customization

#### Without GPU
If you don't have an NVIDIA GPU, remove the GPU configuration:

```yaml
# In docker-compose.yml, remove this section from ollama service:
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: all
          capabilities: [gpu]
```

#### Adjust Resources
Modify memory/CPU limits in `docker-compose.yml`:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
```

## 🐛 Troubleshooting

### Ollama Connection Issues
```bash
# Check if Ollama is running
docker compose ps ollama

# Check Ollama logs
docker compose logs ollama

# Verify model is downloaded
docker exec -it ai-mentor-ollama ollama list
```

### Backend Not Connecting to RAG
```bash
# Verify vector store exists
docker compose run --rm backend ls -la /app/rag_module/vectorstore/chroma_db

# Rebuild vector store if missing
docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
```

### Frontend Can't Reach Backend
```bash
# Check backend health
curl http://localhost:8000/health

# Check nginx logs
docker compose logs frontend

# Verify proxy configuration
docker compose exec frontend cat /etc/nginx/conf.d/default.conf
```

### Model Not Loading
```bash
# Check if model directory exists
docker compose run --rm backend ls -la /app/ml_defect_detector/models/

# Check backend logs
docker compose logs backend

# If model missing, train it first or use static analysis only
```

## 📈 Performance Tips

1. **Use GPU**: Install NVIDIA Container Toolkit for GPU acceleration
2. **Increase Memory**: Allocate more RAM to Docker Desktop (8GB minimum)
3. **Pre-download Models**: Pull Ollama models before first run
4. **Persistent Volumes**: Keep model/vectorstore volumes for faster restarts

## 🛠️ Maintenance

### Update Services
```bash
# Pull latest images
docker compose pull

# Rebuild containers
docker compose up --build
```

### Clean Up
```bash
# Stop all services
docker compose down

# Remove volumes (WARNING: deletes models and data)
docker compose down -v

# Remove images
docker compose down --rmi all
```

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f ollama
```

## 📝 License

[Your License Here]

## 🤝 Contributing

[Your Contributing Guidelines]

## 📧 Support

For issues and questions:
- Open an issue on GitHub
- Check the troubleshooting section
- Review API documentation at http://localhost:8000/docs

---

**Made with ❤️ by [Your Team Name]**
