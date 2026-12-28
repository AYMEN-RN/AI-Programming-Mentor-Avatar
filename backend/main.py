"""HTTP API that connects the detector, static analysis, tests and RAG mentor."""

from contextlib import asynccontextmanager
<<<<<<< HEAD
=======
import os
>>>>>>> origin/ai-project
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
<<<<<<< HEAD
=======
from fastapi.middleware.cors import CORSMiddleware
>>>>>>> origin/ai-project

from backend.schemas import AnalyzeRequest, MentorRequest, TestRequest
from backend.services import detect_code, load_detector, mentor_answer
from backend.test_runner import RestrictedSnippetError, run_tests

ROOT = Path(__file__).resolve().parents[1]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.detector = None
    app.state.model_error = None
    try:
        app.state.detector = load_detector()
    except Exception as exc:  # API stays usable for static checks if optional model load fails.
        app.state.model_error = f"{type(exc).__name__}: {exc}"
    yield


app = FastAPI(
    title="AI Programming Mentor API",
    version="1.0.0",
    description="API d'analyse de code Python, d'exécution limitée de tests et d'explication RAG.",
    lifespan=lifespan,
)

<<<<<<< HEAD
=======
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

>>>>>>> origin/ai-project

@app.get("/health", tags=["system"])
def health() -> dict[str, Any]:
    detector = getattr(app.state, "detector", None)
    rag_ready = (
        (ROOT / "rag_module" / "data" / "processed" / "python_chunks.jsonl").is_file()
        and (ROOT / "rag_module" / "vectorstore" / "chroma_db").is_dir()
    )
    return {
        "status": "ok",
        "detector_available": detector is not None,
<<<<<<< HEAD
        "model_error": getattr(app.state, "model_error", None),
        "rag_data_ready": rag_ready,
=======
        "detector_model": getattr(detector, "model_name", None),
        "model_error": getattr(app.state, "model_error", None),
        "rag_data_ready": rag_ready,
        "ollama_host": os.getenv("OLLAMA_HOST", "http://localhost:11434"),
>>>>>>> origin/ai-project
    }


@app.post("/analyze", tags=["analysis"])
def analyze(request: AnalyzeRequest) -> dict[str, Any]:
    try:
        return detect_code(request.code, app.state.detector, request.explain_lines, request.top_k)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Échec de l'analyse: {type(exc).__name__}") from exc


@app.post("/tests/run", tags=["tests"])
def execute_tests(request: TestRequest) -> dict[str, Any]:
    try:
        return run_tests(request.code, request.tests, request.timeout_seconds)
    except RestrictedSnippetError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/mentor", tags=["mentor"])
def mentor(request: MentorRequest) -> dict[str, Any]:
    try:
        detection = detect_code(request.code, app.state.detector, request.explain_lines, request.top_k)
        if not detection.get("model_available") and detection.get("static_analysis", {}).get("valid_syntax"):
            raise HTTPException(status_code=503, detail="Le modèle CodeBERT est indisponible. Configurez MENTOR_MODEL_DIR pour activer le mentor complet.")
        return mentor_answer(request.code, detection, request.question, request.top_k_docs)
    except HTTPException:
        raise
    except (ValueError, ImportError, FileNotFoundError) as exc:
        raise HTTPException(status_code=503, detail=f"RAG indisponible: {exc}") from exc
    except Exception as exc:
<<<<<<< HEAD
        raise HTTPException(status_code=503, detail=f"Échec du mentor: {type(exc).__name__}") from exc
=======
        raise HTTPException(status_code=503, detail=f"Échec du mentor ({type(exc).__name__}): {exc}") from exc
>>>>>>> origin/ai-project
