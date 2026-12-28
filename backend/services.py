"""Adapters around the student 1 detector and student 2 RAG modules."""

from __future__ import annotations

import ast
import importlib
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ML_ROOT = ROOT / "ml_defect_detector"
RAG_ROOT = ROOT / "rag_module"


def static_analysis(code: str) -> dict[str, Any]:
    """Parse code and return compiler diagnostics with 1-based locations."""
    try:
        ast.parse(code)
        compile(code, "<submitted_code>", "exec")
    except (SyntaxError, IndentationError, TabError) as exc:
        return {
            "valid_syntax": False,
            "diagnostics": [{
                "kind": type(exc).__name__,
                "message": exc.msg,
                "line": exc.lineno,
                "column": exc.offset,
                "source_line": exc.text.rstrip("\n") if exc.text else None,
            }],
        }
    return {"valid_syntax": True, "diagnostics": []}


def load_detector() -> Any | None:
<<<<<<< HEAD
    """Load CodeBERT once when its local fine-tuned checkpoint is present."""
    model_dir = Path(os.getenv("MENTOR_MODEL_DIR", ML_ROOT / "models" / "codebert_python"))
    if not model_dir.is_dir():
        return None
    sys.path.insert(0, str(ML_ROOT))
    module = importlib.import_module("src.detector")
    return module.CodeDefectDetector(model_dir=str(model_dir))
=======
    """Load CodeBERT when present, or fall back to the trained TF-IDF baseline."""
    if str(ML_ROOT) not in sys.path:
        sys.path.insert(0, str(ML_ROOT))

    model_dir = Path(os.getenv("MENTOR_MODEL_DIR", ML_ROOT / "models" / "codebert_python"))
    has_codebert_weights = (
        model_dir.is_dir()
        and (model_dir / "config.json").is_file()
        and (
            (model_dir / "model.safetensors").is_file()
            or (model_dir / "pytorch_model.bin").is_file()
        )
    )
    module = importlib.import_module("src.detector")
    if has_codebert_weights:
        return module.CodeDefectDetector(model_dir=str(model_dir))

    baseline_path = ML_ROOT / "models" / "baseline" / "tfidf_logreg.joblib"
    if not baseline_path.is_file():
        train_csv = ML_ROOT / "data" / "processed" / "train.csv"
        if train_csv.is_file():
            train_baseline = importlib.import_module("src.train_baseline")
            train_baseline.main()

    if baseline_path.is_file():
        return module.BaselineDefectDetector(model_path=str(baseline_path))

    return None
>>>>>>> origin/ai-project


def detect_code(code: str, detector: Any | None, explain_lines: bool, top_k: int) -> dict[str, Any]:
    """Prefer CodeBERT when available, while always returning parser feedback."""
    syntax = static_analysis(code)
    if not syntax["valid_syntax"]:
        return {
            "has_defect": True,
            "predicted_label": "syntax_error",
            "confidence": 1.0,
            "top_predictions": [{"label": "syntax_error", "score": 1.0}],
            "probabilities": {"syntax_error": 1.0},
            "suspected_lines": [syntax["diagnostics"][0]["line"]] if syntax["diagnostics"][0]["line"] else [],
            "truncated": False,
            "model_name": "python-ast",
            "device": "cpu",
            "static_analysis": syntax,
        }
    if detector is None:
        return {"static_analysis": syntax, "model_available": False}
    result = detector.predict(code, explain_lines=explain_lines, top_k=top_k)
    result["static_analysis"] = syntax
    result["model_available"] = True
    return result


def mentor_answer(code: str, detection: dict[str, Any], question: str | None, top_k: int) -> dict[str, Any]:
    """Call the existing hybrid retriever and Ollama generator on demand."""
    if str(RAG_ROOT) not in sys.path:
        sys.path.insert(0, str(RAG_ROOT))
    retriever = importlib.import_module("retrieval.hybrid_retriever")
    generator = importlib.import_module("generation.llm_generator")
    context = retriever.retrieve_for_detection(
        code=code,
        detection=detection,
        question=question,
        top_k=top_k,
    )
    return generator.generate_answer(code, detection, context, question=question)
