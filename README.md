# AI Programming Mentor Avatar

An intelligent Python programming mentor that combines **machine-learning code defect detection**, **retrieval-augmented explanations (RAG)**, and an **interactive 3D avatar with voice synthesis**. Students write or paste Python code, the system detects likely defects, retrieves relevant official Python documentation, asks a local LLM (via Ollama) for a pedagogical explanation, and the avatar speaks the answer while highlighting the suspected lines.

---

## Features

- **Static analysis + AST hints** — Python `ast` / `compile` check with exact line and column diagnostics, plus deterministic AST hints for common mistakes (bare expressions like `total + num`, out-of-range indices, string/number concatenation).
- **ML defect detection** — Fine-tuned **CodeBERT** (`microsoft/codebert-base`) classifies code into 6 categories and highlights suspected lines (ML occlusion + AST hint lines); falls back to a lightweight **TF-IDF + Logistic Regression** baseline if CodeBERT weights are missing.
- **RAG-enhanced explanations** — Hybrid retrieval (**BM25 + ChromaDB semantic search**, fused with Reciprocal Rank Fusion) over official Python documentation, followed by generation with **Llama 3.2 via Ollama**. The API returns both Markdown `explanation` and a clean oral `spoken_text` (2–4 sentences, no Markdown/citations/code punctuation) in the requested language (`fr`/`en`).
- **Reliable voice experience** — Web Speech API TTS with strict language-matched voice selection (`fr-FR` / `en-US` / `en-GB`), long-text chunking, cancel-before-speak, Mute / Stop / Replay controls and a FR/EN selector; microphone input (STT) lets students ask their question by voice.
- **Interactive Markdown & editor** — Editor always visible with line numbers, highlighted "Suspected line" badges, one-click buggy samples (SyntaxError, IndexError, TypeError, LogicBug, Clean); explanations rendered with Markdown + syntax-highlighted code blocks.
- **Pytest runner** — Runs user-provided pytest snippets against submitted code in an isolated, time-limited subprocess and reports real pytest output, per-test statuses and exact passed/failed/error counters.
- **3D avatar** — Articulated Three.js mentor (head, blinking eyes, eyebrows, lip-synced mouth, torso, articulated arms/hands) driven by behavioural states: `idle`, `thinking`, `pointing_error`, `explaining`, `success`.
- **Ready for local dev and Docker** — Run natively with Python + Vite, or containerized with Docker Compose.

---

## Architecture

```text
┌──────────────────────────────┐
│ Frontend (React + Vite)      │  Dev:  http://localhost:3001  (Vite proxy /api → :8000)
│ Three.js avatar, code editor │  Docker: http://localhost:3000 (Nginx proxy /api → backend:8000)
└──────────────┬───────────────┘
               │ HTTP/REST (/health, /analyze, /tests/run, /mentor)
┌──────────────▼───────────────┐
│ Backend API (FastAPI :8000)  │  backend/main.py
│  • static analysis           │  backend/services.py
│  • detector orchestration    │  backend/test_runner.py
│  • pytest sandbox runner     │
└───────┬───────────────┬──────┘
        │               │
┌───────▼────────┐  ┌───▼──────────────────────┐
│ ML Detector    │  │ RAG Module               │
│ CodeBERT       │  │  • ingestion (Python      │
│ (or TF-IDF     │  │    docs)                 │
│  baseline)     │  │  • ChromaDB + BM25 + RRF │
│ 6 classes      │  │  • prompt + generation   │
└────────────────┘  └───────────┬──────────────┘
                                │ POST /api/chat
                        ┌───────▼───────┐
                        │ Ollama        │
                        │ :11434        │
                        │ llama3.2      │
                        └───────────────┘
```

**Defect classes:** `clean`, `syntax_error`, `name_error`, `type_error`, `index_key_error`, `logic_bug`.

---

## Project Structure

```text
.
├── backend/                     # FastAPI backend
│   ├── main.py                  # Routes: /health, /analyze, /tests/run, /mentor
│   ├── schemas.py               # Pydantic request models
│   ├── services.py              # Detector loading, static analysis, RAG bridge
│   ├── test_runner.py           # Restricted pytest subprocess runner
│   ├── bootstrap.py             # Auto-prepares baseline model + RAG data (Docker)
│   ├── tests/                   # Backend unit tests
│   ├── requirements.txt         # Minimal API-only deps
│   ├── requirements-docker.txt  # Unified CPU deps used by backend/Dockerfile
│   └── Dockerfile
│
├── src/                         # React frontend source
│   ├── components/
│   │   ├── Avatar3D/            # Three.js avatar (emotions, speaking, pointing)
│   │   ├── CodeEditor/          # Code input + error line highlighting
│   │   ├── TestResults/         # Pytest output display
│   │   └── VoiceSystem/         # Browser speech synthesis controls
│   ├── services/api.js          # Axios client (base URL: VITE_API_URL or /api)
│   ├── App.jsx                  # Main application
│   ├── App.css
│   └── main.jsx
├── frontend/                    # Docker frontend image (Nginx config)
├── ml_defect_detector/          # CodeBERT + TF-IDF detector module
│   ├── src/                     # build_dataset, train_baseline, train_codebert,
│   │                            # evaluate_model, calibrate_threshold, detector
│   ├── data/processed/          # train/val/test CSV splits
│   ├── models/                  # codebert_python/, baseline/ (local weights)
│   ├── results/                 # Metrics, plots, error analysis
│   ├── tests/
│   └── README.md                # Detailed ML report
├── rag_module/                  # RAG module
│   ├── ingestion/               # download_docs, chunk_docs, inspect_docs
│   ├── embeddings/              # build_vectorstore (ChromaDB)
│   ├── retrieval/               # hybrid_retriever (BM25 + vector + RRF)
│   ├── generation/              # prompts + Ollama generator
│   ├── tests/
│   ├── data/ and vectorstore/   # Generated locally (not tracked)
│   └── README.md                # Detailed RAG documentation
├── scripts/                     # setup.sh / setup.ps1 helpers
├── captures/                    # Screenshots and architecture schema
├── docker-compose.yml           # GPU-ready compose (backend + frontend)
├── docker-compose.cpu.yml       # CPU-only compose variant
├── package.json                 # Frontend deps and scripts (Vite, React, Three.js)
├── vite.config.js               # Dev server :3001 + /api proxy to :8000
├── requirements.txt             # Unified Python deps for local development
└── .env.example                 # Environment variable template
```

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and npm
- **Ollama** installed and running locally (default `http://localhost:11434`)
- **Docker Desktop** (optional, for containerized deployment)
- **8 GB+ RAM** (16 GB recommended if running CodeBERT and the LLM together)

---

## Quick Start — Local Development (Windows/macOS/Linux)

### 1. Install Python dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate         # Linux/macOS
python -m pip install -r requirements.txt
```

> GPU users: install a CUDA build of PyTorch first (`https://pytorch.org/get-started/locally/`), then install the requirements.
> CodeBERT weights are expected in `ml_defect_detector/models/codebert_python/` (set `MENTOR_MODEL_DIR` to override). If absent, the backend automatically falls back to `ml_defect_detector/models/baseline/tfidf_logreg.joblib`.

### 2. Prepare the RAG knowledge base (one time)

```powershell
python rag_module/ingestion/download_docs.py
python rag_module/ingestion/chunk_docs.py
python rag_module/embeddings/build_vectorstore.py
```

This downloads 9 official Python documentation pages, splits them into ~1000-character chunks (200 overlap), and builds the `python_documentation` ChromaDB collection in `rag_module/vectorstore/chroma_db`. The first run downloads the `all-MiniLM-L6-v2` embedding model.

### 3. Start Ollama and pull the model

```powershell
ollama pull llama3.2:latest
ollama list
```

If Ollama is already running (tray app or service), do **not** start `ollama serve` again.

### 4. Start the backend (terminal 1)

```powershell
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

- API base: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

The API starts even without CodeBERT, ChromaDB or Ollama; `/health` reports what is ready and `/analyze` still performs static analysis.

### 5. Start the frontend (terminal 2)

```powershell
npm install
npm run dev
```

Open **`http://localhost:3001`**. Vite proxies `/api/*` to `http://localhost:8000` (configured in `vite.config.js`), so no CORS setup is needed.

---

## Quick Start — Docker Compose

The compose files run **backend** (`:8000`) and **frontend** (`:3000`). Ollama is expected to run on the **host** and is reached from the container through `host.docker.internal:11434`.

```powershell
# 1. Ollama on the host: pull the model used in compose
ollama pull llama3.2:1b

# 2. Copy environment template (optional; compose already sets defaults)
Copy-Item .env.example .env

# 3. Build and start
docker compose up --build

# CPU-only variant (same behavior, no NVIDIA reservation)
docker compose -f docker-compose.cpu.yml up --build
```

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000` (`/docs` for Swagger)
- On startup `backend/bootstrap.py` uses the local CodeBERT checkpoint if present, otherwise trains the TF-IDF baseline from `data/processed/train.csv`, and builds the RAG chunks + ChromaDB index if they are missing (requires internet on first run).
- Stop with `docker compose down` (add `-v` to also delete the Hugging Face cache volume).

Helper scripts `run.ps1`, `start.bat`, `stop.bat`, `logs.bat`, `check-health.ps1` wrap common Docker commands.

---

## Configuration

Copy `.env.example` to `.env` if you want to customize values. For local (non-Docker) runs, set them in your shell environment.

| Variable | Default | Description |
|---|---|---|
| `MENTOR_MODEL_DIR` | `ml_defect_detector/models/codebert_python` (Docker: `/app/ml_defect_detector/models/codebert_python`) | Path to the fine-tuned CodeBERT checkpoint directory |
| `OLLAMA_HOST` | `http://localhost:11434` (compose: `http://host.docker.internal:11434`) | Ollama API base URL |
| `OLLAMA_MODEL` | `llama3.2:latest` (compose: `llama3.2:1b`) | Ollama chat model used for explanations |
| `OLLAMA_TIMEOUT_SECONDS` | `120` | Generation timeout in seconds |
| `OLLAMA_NUM_PREDICT` | `320` | Maximum tokens generated per answer |
| `VITE_API_URL` | `/api` (Vite proxy targets `http://localhost:8000`) | Frontend API base URL. For a direct backend connection use `http://localhost:8000` (CORS is open) |

> The `OLLAMA_*` variables are read when `rag_module/generation/llm_generator.py` is first imported, so set them before starting the backend.

---

## API Reference

Base URL: `http://localhost:8000`

### `GET /health`

Returns API status and availability of the detector, RAG data and Ollama URL.

```json
{
  "status": "ok",
  "detector_available": true,
  "detector_model": "microsoft/codebert-base",
  "model_error": null,
  "rag_data_ready": true,
  "ollama_host": "http://localhost:11434"
}
```

### `POST /analyze`

Runs static analysis + ML defect detection.

**Request:**

```json
{
  "code": "def add(a, b):\n    return a + b\n",
  "explain_lines": true,
  "top_k": 3
}
```

- `code`: 1–30,000 characters (required)
- `explain_lines`: boolean, default `true` (computes suspected lines by occlusion when a defect is detected)
- `top_k`: 1–6, default `3`

**Response (CodeBERT / baseline available):**

```json
{
  "has_defect": true,
  "predicted_label": "index_key_error",
  "confidence": 0.9625,
  "top_predictions": [
    {"label": "index_key_error", "score": 0.9625},
    {"label": "clean", "score": 0.0118},
    {"label": "logic_bug", "score": 0.0108}
  ],
  "probabilities": {"clean": 0.0118, "syntax_error": 0.004, "name_error": 0.0042, "type_error": 0.0066, "index_key_error": 0.9625, "logic_bug": 0.0108},
  "suspected_lines": [2],
  "truncated": false,
  "model_name": "microsoft/codebert-base",
  "device": "cpu",
  "static_analysis": {"valid_syntax": true, "diagnostics": []},
  "model_available": true,
  "ast_hints": ["Line 2: 'numbers[len(numbers)]' is always out of range; the last valid index is len(...) - 1."],
  "ast_hint_lines": [2]
}
```

If the code has invalid syntax, the response is immediate with `predicted_label: "syntax_error"`, `model_name: "python-ast"`, and location details in `static_analysis.diagnostics`. If no detector is loaded, the response contains `{"static_analysis": ..., "model_available": false, "ast_hints": [...]}`. Invalid requests return HTTP `422`.

### `POST /tests/run`

Runs pytest tests against submitted code in a temporary directory and subprocess (max 10 s).

**Request:**

```json
{
  "code": "def add(a, b):\n    return a + b\n",
  "tests": "from student_code import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
  "timeout_seconds": 5
}
```

**Response:**

```json
{
  "status": "passed",
  "passed": true,
  "return_code": 0,
  "exit_code": 0,
  "generated_tests": "from student_code import add\n...",
  "passed_count": 1,
  "failed": 0,
  "stdout": "... pytest -v output ...\n1 passed in 0.04s\n",
  "stderr": "",
  "timeout_seconds": 5,
  "duration_seconds": 0.97,
  "counts": {"passed": 1, "failed": 0, "errors": 0, "skipped": 0, "total": 1},
  "tests": [{"name": "test_add", "node_id": "test_student.py::test_add", "status": "PASSED"}]
}
```

A run is only marked `passed` when pytest exits with code 0 and reports no failed/errored tests. The frontend never shows a passing status without this real execution evidence. A submitted script with a `SyntaxError` is accepted by `/tests/run` so pytest reports the real compiler error at import time (instead of an HTTP 422).

`suspected_lines`/test code restrictions: imports are forbidden in the submitted code; tests may only import `pytest` and `student_code`; dunder attributes and dangerous builtins (`eval`, `exec`, `open`, …) are rejected with HTTP `422`. This is a demo-level guard, **not** a complete security sandbox — do not expose it to untrusted code without OS-level isolation.

### `POST /tests/generate`

Dynamically generates pytest tests for the **submitted code** (generation only by default — no execution). Real function names and parameters are extracted with `ast.parse()` (regex fallback when the code has a `SyntaxError`), tests are generated by the LLM (validated with `ast.parse()` + sandbox import rules), with a deterministic fallback based on the real function names. Never falls back to a hardcoded function name.

**Request:**

```json
{"code": "def calculate_cart_total(shopping_cart):\n    return sum(i['price'] * i['quantity'] for i in shopping_cart)\n", "language": "fr", "timeout_seconds": 5, "execute": false}
```

**Response:** `{generated_tests, functions, source ("llm" | "fallback"), language}`. Nothing is executed unless `"execute": true` is explicitly passed (or the user clicks **Run Tests** which calls `/tests/run`); in that case execution fields `passed, passed_count, failed, exit_code, status, stdout, stderr, counts, tests, duration_seconds, timeout_seconds` are also returned.

### `POST /fix`

Repairs any Python script (syntax errors, type errors such as `"quantity": "2"`, logic bugs, wrong indices). The LLM returns only the complete corrected script inside a single fenced python code block; the backend extracts the block, cleans prose, validates with `ast.parse()`, applies targeted syntax repair if needed and performs one LLM retry with the exact AST error. Deterministic AST-guided repairs are applied as a final safety net.

**Request:** `{"code": "...", "detection_result": {...}, "question": "...", "language": "fr"}`

**Response:** `{"corrected_code": "...", "fixed_code": "...", "changed": true, "valid_syntax": true, "source": "llm" | "llm+auto_repair" | "llm_retry" | "deterministic", "message": ""}`. The frontend calls `/fix`, replaces the editor content and clears stale highlights, detection and tests. It does **not** generate or execute tests automatically: the user clicks **Generate tests** then **Run Tests** when ready.

### `POST /mentor`

Full pipeline: detection → hybrid retrieval → Ollama explanation.

**Request:**

```json
{
  "code": "numbers = [10, 20, 30]\nprint(numbers[5])\n",
  "question": "Why does this fail?",
  "explain_lines": true,
  "top_k": 3,
  "top_k_docs": 5,
  "language": "en"
}
```

- `question`: optional, max 2,000 characters
- `top_k_docs`: 1–10, default `5`
- `language`: `"auto"` (default), `"fr"` or `"en"` — controls the language of the Markdown explanation, the oral `spoken_text` and the TTS voice used by the frontend

**Response:**

```json
{
  "detection": {
    "has_defect": true,
    "predicted_label": "index_key_error",
    "confidence": 0.96,
    "top_predictions": [],
    "probabilities": {},
    "suspected_lines": [2],
    "truncated": false,
    "ast_hints": ["..."]
  },
  "analysis": {
    "answer": "### Problem\n...Markdown explanation with citations [Source 1]...",
    "explanation": "### Problem\n...same Markdown explanation...",
    "spoken_text": "The code accesses an index that is outside the list. Use the last valid index instead, then run the tests again."
  },
  "explanation": "### Problem\n...Markdown explanation...",
  "spoken_text": "The code accesses an index that is outside the list. Use the last valid index instead, then run the tests again.",
  "language": "en",
  "sources": [
    {"id": "Source 1", "title": "Built-in Exceptions", "url": "https://docs.python.org/3/library/exceptions.html"}
  ],
  "model": "llama3.2:latest"
}
```

`spoken_text` is always derived/sanitized separately from the Markdown: 2–4 natural spoken sentences, no `**`, headings, backticks, `[Source N]` citations or raw code punctuation (`()`, `{}`, `:=`, …), in the same language as the explanation. Legacy clients can keep reading `analysis.answer`.

Returns HTTP `503` when the detector, RAG index (chunks + ChromaDB) or Ollama is unavailable.

---

## Modules

### ML Defect Detector (`ml_defect_detector/`)

- Two models: **CodeBERT** fine-tuned on 6 classes (test accuracy **0.6714**, F1 macro **0.6780**) and **TF-IDF + LogisticRegression** baseline (accuracy **0.5440**).
- Dataset built from MBPP, HumanEval and CodeSearchNet Python, splits 70/15/15 with anti-leakage deduplication; balanced 650/140/140 examples per class.
- Full metrics, confusion matrices, training curves, error analysis and retraining instructions are in [`ml_defect_detector/README.md`](ml_defect_detector/README.md).

Retrain from scratch (optional — files already exist in the repo for the baseline; CodeBERT weights are local):

```powershell
Set-Location ml_defect_detector
python src/build_dataset.py      # downloads source datasets (needs internet)
python src/train_baseline.py     # TF-IDF baseline (~1 min)
python src/train_codebert.py     # CodeBERT fine-tuning (long on CPU; GPU recommended)
python src/evaluate_model.py     # reports, matrices, curves
Set-Location ..
```

### RAG Module (`rag_module/`)

- **Ingestion:** downloads 9 Python docs pages → `data/raw/python_docs.jsonl`
- **Chunking:** 1000-char chunks, 200 overlap → `data/processed/python_chunks.jsonl`
- **Indexing:** `sentence-transformers/all-MiniLM-L6-v2` embeddings → ChromaDB `python_documentation` (`vectorstore/chroma_db`)
- **Retrieval:** BM25 (`rank-bm25`) + vector search, fused via RRF (`K = 60`), top 20 candidates per method
- **Generation:** builds a compact prompt (max 3 chunks × 800 chars) and calls Ollama `/api/chat` with `temperature=0.2`, `num_ctx=4096`, `num_predict=320`
- See [`rag_module/README.md`](rag_module/README.md) for details.

### Frontend (`src/`)

1. Write/paste Python code in the always-visible editor (line numbers, highlighted suspected lines with badges) or load a one-click sample: `LogicBug`, `SyntaxError`, `IndexError`, `TypeError`, `Clean`.
2. Optionally type a question or dictate it with the **Mic** button (Web Speech API STT; French/English recognition follows the selected language).
3. Click **Analyze Code** — calls `/analyze` (CodeBERT + AST + AST hints); if a defect or question exists, calls `/mentor` and renders the Markdown explanation with syntax-highlighted code blocks, the spoken version, sources, and speaks `spoken_text` with a strictly language-matched voice.
4. The **Pytest Runner** panel is always visible and fully manual (nothing runs automatically, to avoid unnecessary resource usage). Any edit in the editor, **Analyze Code**, **Apply Fix** or loading an example immediately clears old tests/results. Click **Generate tests** to call `/tests/generate` and build tests for the current code (real function names via AST/regex + LLM + deterministic fallback); tests are only displayed, not executed. Review/edit them, then click **Run Tests** (`/tests/run`) to execute them in the sandbox and inspect per-test statuses, exact passed/failed/errors counters and the raw pytest stdout/stderr.
5. **Apply Fix** calls `/fix` (LLM code block extraction + `ast.parse()` validation + automatic syntax repair + retry + deterministic fallback). The corrected script replaces the editor content and stale highlights/detection/tests are cleared. Click **Generate tests** then **Run Tests** to validate the fix; when pytest passes after a fix, the avatar reaches the `success` state.
6. Under the 3D avatar: behavioural state indicator (`idle`, `thinking`, `pointing_error`, `explaining`, `success`), FR/EN selector, **Mic**, **Stop**, **Replay** and **Mute** controls. TTS uses `onstart`/`onboundary`/`onend` to drive the avatar's lip-sync.
7. Status pills show API / detector (CodeBERT + AST) / RAG / Ollama model availability.

---

## Testing

```powershell
# Backend unit tests (static analysis, AST hints, spoken_text sanitizer, pytest runner)
python -m pytest backend/tests -q

# ML detector tests (loads CodeBERT; requires torch + transformers)
python -m pytest ml_defect_detector/tests -q

# RAG integration scripts (require built index; mentor tests also need Ollama)
Set-Location rag_module
python -m tests.test_hybrid_retrieval
python -m tests.test_mentor_integration
python -m tests.test_six_categories
Set-Location ..
```

Quick API smoke tests:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health

$body = @{ code = "def add(a, b):`n    return a + b`n"; explain_lines = $true; top_k = 3 } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/analyze -Method Post -ContentType "application/json" -Body $body
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `FileNotFoundError: RAG chunks file not found` / `/mentor` returns 503 | Build the RAG index: run the 3 ingestion/embedding scripts (or `docker compose up` which triggers `backend/bootstrap.py`) |
| `Cannot connect to Ollama at http://localhost:11434` | Start Ollama (`ollama serve` or the desktop app) and verify `ollama list` contains the configured `OLLAMA_MODEL` |
| `model "llama3.2:latest" not found` | `ollama pull llama3.2:latest`, or set `OLLAMA_MODEL=llama3.2:1b` to match Docker defaults |
| Port 11434 already in use | Ollama is already running; do not start `ollama serve` again |
| `detector_model: null` / "ML defect model is unavailable" | Ensure `ml_defect_detector/models/codebert_python` exists (or `MENTOR_MODEL_DIR` points to it); otherwise the TF-IDF baseline is used, or train it with `python ml_defect_detector/src/train_baseline.py` |
| Frontend shows `Network Error` | Backend not running on port 8000; start Uvicorn and open `http://localhost:8000/health` |
| PowerShell blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current session |
| Docker frontend can't reach Ollama | Keep Ollama running on the host; compose uses `host.docker.internal:11434` |
| First RAG build slow | It downloads `all-MiniLM-L6-v2` (~90 MB) and embeds the chunks; subsequent runs load from cache |

---

## Notes

- Generated data (`rag_module/data/`, `rag_module/vectorstore/`) and trained model weights (`ml_defect_detector/models/*`) are local artifacts; if missing, rebuild/train using the commands above.
- `captures/` contains screenshots and the technical architecture diagram used for project documentation.
- License / team information: add your course/team details here before publishing.
