"""Bootstrap ML baseline model and RAG vectorstore if missing inside the container."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ML_ROOT = ROOT / "ml_defect_detector"
RAG_ROOT = ROOT / "rag_module"


def ensure_ml_model() -> None:
    codebert_dir = Path(os.getenv("MENTOR_MODEL_DIR", ML_ROOT / "models" / "codebert_python"))
    if (codebert_dir / "config.json").is_file() and (
        (codebert_dir / "model.safetensors").is_file()
        or (codebert_dir / "pytorch_model.bin").is_file()
    ):
        print(f"[bootstrap] CodeBERT model found at {codebert_dir}")
        return

    baseline_path = ML_ROOT / "models" / "baseline" / "tfidf_logreg.joblib"
    if baseline_path.is_file():
        print(f"[bootstrap] Baseline ML model found at {baseline_path}")
        return

    train_csv = ML_ROOT / "data" / "processed" / "train.csv"
    if not train_csv.is_file():
        print(f"[bootstrap] Warning: training data missing at {train_csv}; skipping baseline training.")
        return

    print("[bootstrap] Training TF-IDF + LogisticRegression defect detector baseline...")
    if str(ML_ROOT) not in sys.path:
        sys.path.insert(0, str(ML_ROOT))
    from src import train_baseline

    train_baseline.main()
    print("[bootstrap] Baseline ML model ready.")


def ensure_rag_data() -> None:
    raw_file = RAG_ROOT / "data" / "raw" / "python_docs.jsonl"
    chunks_file = RAG_ROOT / "data" / "processed" / "python_chunks.jsonl"
    vectorstore_dir = RAG_ROOT / "vectorstore" / "chroma_db"

    if chunks_file.is_file() and vectorstore_dir.is_dir() and any(vectorstore_dir.iterdir()):
        print("[bootstrap] RAG chunks and ChromaDB vectorstore already ready.")
        return

    if str(RAG_ROOT) not in sys.path:
        sys.path.insert(0, str(RAG_ROOT))

    if not chunks_file.is_file():
        if not raw_file.is_file():
            print("[bootstrap] Downloading official Python documentation for RAG...")
            from ingestion import download_docs

            download_docs.main()

        if raw_file.is_file():
            print("[bootstrap] Chunking Python documentation...")
            from ingestion import chunk_docs

            chunk_docs.main()

    if chunks_file.is_file() and not (vectorstore_dir.is_dir() and any(vectorstore_dir.iterdir())):
        print("[bootstrap] Building ChromaDB vectorstore...")
        from embeddings import build_vectorstore

        build_vectorstore.main()
        print("[bootstrap] RAG vectorstore ready.")
    elif not chunks_file.is_file():
        print("[bootstrap] Warning: RAG chunks could not be created (offline or missing raw docs).")


def main() -> None:
    ensure_ml_model()
    try:
        ensure_rag_data()
    except Exception as exc:
        print(f"[bootstrap] Warning: RAG initialization failed ({type(exc).__name__}: {exc})")


if __name__ == "__main__":
    main()
