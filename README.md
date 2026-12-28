<<<<<<< HEAD
# AI Programming Mentor Avatar — Backend API

Cette branche ajoute le backend FastAPI de l'étudiant 3 et relie les modules disponibles sur `main` : le détecteur CodeBERT de l'étudiant 1 et le RAG Python de l'étudiant 2.

## Fonctions

- Analyse syntaxique Python toujours disponible, avec ligne et colonne en cas d'erreur.
- Utilisation de CodeBERT lorsque le checkpoint fine-tuné est présent.
- Exécution de tests pytest demandés par l'utilisateur dans un processus séparé avec délai maximal.
- Route mentor qui appelle la recherche documentaire hybride puis Ollama.
- Documentation interactive OpenAPI exposée par FastAPI.

## Endpoints

La capture ci-dessous montre les quatre routes disponibles dans Swagger :

![Liste des endpoints Swagger](captures/endpoints.png)

### `GET /health`

Aucun corps de requête. Retourne l'état de l'API, la disponibilité du checkpoint CodeBERT et un message d'erreur de chargement éventuel.

Exemple de réponse :

```json
{"status":"ok","detector_available":false,"model_error":null,"rag_data_ready":false}
```

### `POST /analyze`

Reçoit `code` (1 à 30 000 caractères), `explain_lines` (booléen, facultatif, défaut `true`) et `top_k` (entier de 1 à 6, défaut `3`). Retourne les diagnostics syntaxiques et, si le modèle est installé, les classes, probabilités et lignes suspectes de CodeBERT. Une erreur de syntaxe est renvoyée directement par l'analyseur Python.

```json
{"code":"def add(a, b):\\n    return a + b","explain_lines":true,"top_k":3}
```

Sans checkpoint, le résultat contient `model_available: false` et l'analyse syntaxique. Les erreurs de validation renvoient HTTP 422.

### `POST /tests/run`

Reçoit `code`, `tests` (pytest, qui importe le module avec `from student_code import ...`) et `timeout_seconds` (1 à 10, défaut `5`). Retourne `status` (`passed`, `failed` ou `timeout`), `passed`, le code retour et les sorties pytest. Les imports sont refusés dans le code étudiant. Les tests peuvent importer `pytest` et `student_code`.

```json
{
  "code":"def add(a, b):\\n    return a + b\\n",
  "tests":"from student_code import add\\n\\ndef test_add():\\n    assert add(2, 3) == 5\\n",
  "timeout_seconds":5
}
```

Le processus séparé, le filtrage syntaxique et le délai borné conviennent aux démonstrations avec de petits exercices de confiance. Ils ne forment pas une frontière de sécurité complète pour du code hostile. Pour une exposition publique ou des soumissions non fiables, exécuter les tests dans un conteneur isolé avec des limites système.

### `POST /mentor`

Reçoit les champs de `/analyze`, plus `question` (facultatif, jusqu'à 2 000 caractères) et `top_k_docs` (1 à 10, défaut `5`). Lance le détecteur, récupère les passages pertinents avec le retriever hybride, puis demande à Ollama de générer une explication avec ses sources. Retourne `detection`, `analysis`, `sources` et `model`. Retourne HTTP 503 si le checkpoint, la base RAG ou Ollama manque.

## Installation et démarrage

Commandes PowerShell depuis la racine du dépôt :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

Pour utiliser le modèle CodeBERT et le RAG, installer aussi les dépendances de leurs modules :

```powershell
python -m pip install -r ml_defect_detector/requirements.txt
python -m pip install -r rag_module/requirements.txt
```

Le checkpoint CodeBERT n'est pas inclus dans Git. Place-le dans `ml_defect_detector/models/codebert_python`, ou définis son chemin avant le démarrage :

```powershell
$env:MENTOR_MODEL_DIR = "C:\chemin\vers\codebert_python"
```

Démarrer l'API :

```powershell
python -m uvicorn backend.main:app --reload
```

Ouvrir `http://127.0.0.1:8000/docs` pour explorer et appeler les endpoints. L'API démarre sans checkpoint afin de laisser disponible `/health`, `/analyze` syntaxique et `/tests/run`.

## Préparer et démarrer le RAG

Depuis la racine du dépôt, créer les documents et l'index dans cet ordre :

```powershell
python rag_module/ingestion/download_docs.py
python rag_module/ingestion/chunk_docs.py
python rag_module/embeddings/build_vectorstore.py
```

Ces étapes créent successivement les documents bruts, les passages découpés et l’index ChromaDB. Il faut les refaire sur une nouvelle installation, car les fichiers générés ne sont pas suivis par Git. La construction des embeddings peut prendre quelques minutes et télécharger `all-MiniLM-L6-v2` au premier lancement.

Installer puis démarrer Ollama et télécharger le modèle de génération :

```powershell
ollama pull llama3.2:latest
ollama serve
```

Si Ollama est déjà démarré par son application ou un autre terminal, ne relance pas `ollama serve` : l’erreur de port 11434 déjà utilisé indique généralement qu’il écoute déjà. Vérifie avec `ollama list` ou `Invoke-RestMethod http://127.0.0.1:11434/api/tags`.

Garder Ollama et l’API dans deux terminaux séparés. Les données documentaires, l’index ChromaDB et les poids du modèle CodeBERT sont générés localement et ignorés par Git.

## Générer le dataset et entraîner le détecteur

Ces commandes sont nécessaires uniquement si les fichiers correspondants ne sont pas déjà présents dans `ml_defect_detector/data/processed` et `ml_defect_detector/models`. Depuis la racine du dépôt, activer `.venv`, installer les dépendances indiquées plus haut, puis entrer dans le module ML :

```powershell
Set-Location ml_defect_detector
```

Créer les splits d’entraînement, de validation et de test. Le script récupère les sources de code Python ; une connexion Internet est requise :

```powershell
python src/build_dataset.py
```

Entraîner d’abord la baseline TF-IDF (facultatif, utile pour la comparaison), puis CodeBERT :

```powershell
python src/train_baseline.py
python src/train_codebert.py
```

L’entraînement CodeBERT télécharge le modèle de base au premier lancement. Sur CPU, il peut durer environ sept heures. Les métriques et l’historique sont écrits dans `results/`, et le modèle final dans `models/codebert_python/`. Le script actuel recommence l’entraînement lorsqu’il est relancé ; les checkpoints et le modèle restent locaux et ne sont pas inclus dans le dépôt.

Pour produire les matrices, courbes et l’analyse à partir des modèles entraînés :

```powershell
python src/evaluate_model.py
Set-Location ..
```

Les scripts de calibration (`src/calibrate_threshold.py`) sont facultatifs ; ils ne sont pas nécessaires au lancement de l’API.

## Ordre complet sur une nouvelle machine

1. Créer et activer `.venv`, puis installer `backend/requirements.txt`, `ml_defect_detector/requirements.txt` et `rag_module/requirements.txt`.
2. Générer le dataset et entraîner CodeBERT avec les commandes ci-dessus, sauf si le checkpoint a déjà été récupéré séparément.
3. Construire le corpus et l’index RAG avec les trois scripts dans l’ordre indiqué.
4. Installer/démarrer Ollama et récupérer `llama3.2:latest`.
5. Démarrer l’API depuis la racine : `python -m uvicorn backend.main:app --reload`.
6. Ouvrir Swagger à `http://127.0.0.1:8000/docs` et vérifier `/health`, puis essayer `/analyze`, `/tests/run` et `/mentor`.

Pour un démarrage quotidien après préparation, il suffit d’activer `.venv`, de s’assurer qu’Ollama tourne, puis de lancer Uvicorn. Ne relance pas l’entraînement ni la construction RAG si leurs fichiers locaux sont encore présents.

## Tester l'application

### Tests automatisés du backend

Depuis la racine du dépôt avec l'environnement activé :

```powershell
python -m pytest backend/tests -q
```

### Appels HTTP rapides

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health

$body = @{
  code = "def add(a, b):`n    return a + b`n"
  explain_lines = $true
  top_k = 3
} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/analyze -Method Post -ContentType "application/json" -Body $body
```

Pour vérifier `/tests/run` et `/mentor`, utiliser les exemples JSON ci-dessus depuis `/docs`. `/mentor` nécessite le checkpoint, l'index RAG construit et Ollama démarré.

## Organisation du code

```text
backend/
├── main.py          # Application FastAPI et routes HTTP
├── schemas.py       # Validation des requêtes
├── services.py      # Adaptateurs analyse, CodeBERT et RAG
├── test_runner.py   # Lancement borné des tests pytest
└── tests/           # Tests ciblés du backend
```

Les poids CodeBERT et les données RAG restent gérés par leurs modules respectifs. Le backend charge le détecteur une fois au démarrage et importe les dépendances lourdes du RAG uniquement au premier appel de `/mentor`.
=======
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
>>>>>>> origin/ai-project
