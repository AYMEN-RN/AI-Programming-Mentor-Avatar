"""HTTP API that connects the detector, static analysis, tests and RAG mentor."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.fixer import generate_fixed_code
from backend.schemas import (
    AnalyzeRequest,
    FixRequest,
    GenerateTestsRequest,
    MentorRequest,
    TestRequest,
)
from backend.services import ast_hint_lines, ast_hints, detect_code, load_detector, mentor_answer
from backend.test_generator import generate_tests_for_code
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
        "detector_model": getattr(detector, "model_name", None),
        "model_error": getattr(app.state, "model_error", None),
        "rag_data_ready": rag_ready,
        "ollama_host": os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        "ollama_model": os.getenv("OLLAMA_MODEL", "llama3.2:latest"),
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


@app.post("/tests/generate", tags=["tests"])
def generate_tests(request: GenerateTestsRequest) -> dict[str, Any]:
    """Generate pytest tests dynamically from the real code (no execution by default)."""
    try:
        return generate_tests_for_code(
            request.code,
            language=request.language,
            timeout_seconds=request.timeout_seconds,
            execute=request.execute,
        )
    except RestrictedSnippetError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail=f"Échec de la génération des tests: {type(exc).__name__}"
        ) from exc


@app.post("/fix", tags=["fix"])
def fix_code(request: FixRequest) -> dict[str, Any]:
    """Repair the submitted Python script using LLM output + AST-guided validation."""
    try:
        detection = request.detection_result
        if not detection:
            try:
                detection = detect_code(
                    request.code, getattr(app.state, "detector", None), True, 3
                )
            except Exception:
                hints = ast_hints(request.code)
                detection = {
                    "ast_hints": hints,
                    "ast_hint_lines": ast_hint_lines(hints),
                }
        return generate_fixed_code(
            request.code,
            detection,
            request.question,
            language=request.language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail=f"Échec de la correction: {type(exc).__name__}: {exc}"
        ) from exc


@app.post("/mentor", tags=["mentor"])
def mentor(request: MentorRequest) -> dict[str, Any]:
    try:
        detection = detect_code(request.code, app.state.detector, request.explain_lines, request.top_k)
        if not detection.get("model_available") and detection.get("static_analysis", {}).get("valid_syntax"):
            raise HTTPException(status_code=503, detail="Le modèle CodeBERT est indisponible. Configurez MENTOR_MODEL_DIR pour activer le mentor complet.")
        return mentor_answer(
            request.code,
            detection,
            request.question,
            request.top_k_docs,
            language=request.language,
        )
    except HTTPException:
        raise
    except (ValueError, ImportError, FileNotFoundError) as exc:
        raise HTTPException(status_code=503, detail=f"RAG indisponible: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Échec du mentor ({type(exc).__name__}): {exc}") from exc
