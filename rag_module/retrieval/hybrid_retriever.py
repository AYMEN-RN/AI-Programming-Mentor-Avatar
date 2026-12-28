import json
import re
<<<<<<< HEAD
=======
import threading
>>>>>>> origin/ai-project
from pathlib import Path

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parents[1]

CHUNKS_FILE = BASE_DIR / "data" / "processed" / "python_chunks.jsonl"
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "chroma_db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "python_documentation"

RRF_K = 60

<<<<<<< HEAD
=======
_INIT_LOCK = threading.Lock()
_initialized = False
chunks = []
chunk_by_id = {}
bm25 = None
model = None
client = None
collection = None

>>>>>>> origin/ai-project

def tokenize(text: str) -> list[str]:
    """Convert text into lowercase tokens."""
    return re.findall(r"\w+", text.lower())


<<<<<<< HEAD
print("Loading chunks for BM25...")

with CHUNKS_FILE.open("r", encoding="utf-8") as file:
    chunks = [json.loads(line) for line in file if line.strip()]

if not chunks:
    raise ValueError("No chunks found.")

chunk_by_id = {
    chunk["chunk_id"]: chunk
    for chunk in chunks
}

tokenized_corpus = [
    tokenize(chunk["content"])
    for chunk in chunks
]

bm25 = BM25Okapi(tokenized_corpus)

print(f"BM25 loaded with {len(chunks)} chunks.")

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

client = chromadb.PersistentClient(
    path=str(VECTORSTORE_DIR)
)

collection = client.get_collection(
    name=COLLECTION_NAME
)

print("Hybrid retriever ready.")
=======
def _ensure_initialized() -> None:
    """Lazy-load chunks, BM25 index, embedding model, and Chroma collection."""
    global _initialized, chunks, chunk_by_id, bm25, model, client, collection
    if _initialized:
        return
    with _INIT_LOCK:
        if _initialized:
            return
        if not CHUNKS_FILE.is_file():
            raise FileNotFoundError(f"RAG chunks file not found: {CHUNKS_FILE}")
        if not VECTORSTORE_DIR.is_dir():
            raise FileNotFoundError(f"ChromaDB vectorstore directory not found: {VECTORSTORE_DIR}")

        print("Loading chunks for BM25...")
        with CHUNKS_FILE.open("r", encoding="utf-8") as file:
            loaded_chunks = [json.loads(line) for line in file if line.strip()]

        if not loaded_chunks:
            raise ValueError("No chunks found.")

        loaded_chunk_by_id = {
            chunk["chunk_id"]: chunk
            for chunk in loaded_chunks
        }
        tokenized_corpus = [
            tokenize(chunk["content"])
            for chunk in loaded_chunks
        ]
        loaded_bm25 = BM25Okapi(tokenized_corpus)
        print(f"BM25 loaded with {len(loaded_chunks)} chunks.")

        print("Loading embedding model...")
        loaded_model = SentenceTransformer(MODEL_NAME)

        loaded_client = chromadb.PersistentClient(
            path=str(VECTORSTORE_DIR)
        )
        loaded_collection = loaded_client.get_collection(
            name=COLLECTION_NAME
        )

        chunks = loaded_chunks
        chunk_by_id = loaded_chunk_by_id
        bm25 = loaded_bm25
        model = loaded_model
        client = loaded_client
        collection = loaded_collection
        _initialized = True
        print("Hybrid retriever ready.")
>>>>>>> origin/ai-project


def retrieve_hybrid(
    question: str,
    top_k: int = 5,
    candidate_k: int = 20
) -> dict:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_k < 1 or candidate_k < 1:
        raise ValueError("top_k and candidate_k must be at least 1.")

<<<<<<< HEAD
=======
    _ensure_initialized()

>>>>>>> origin/ai-project
    if collection.count() == 0:
        raise ValueError("The vector collection is empty.")

    candidate_k = min(
        candidate_k,
        len(chunks),
        collection.count()
    )

    # 1. BM25 keyword search
    query_tokens = tokenize(question)
    bm25_scores = bm25.get_scores(query_tokens)

    bm25_indices = sorted(
        range(len(bm25_scores)),
        key=lambda i: bm25_scores[i],
        reverse=True
    )[:candidate_k]

    # 2. Vector semantic search
    question_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    vector_results = collection.query(
        query_embeddings=[question_embedding],
        n_results=candidate_k,
        include=["documents", "metadatas", "distances"]
    )

    # 3. Reciprocal Rank Fusion
    fused_results = {}

    def add_result(chunk_id: str, rank: int, method: str):
        if chunk_id not in fused_results:
            chunk = chunk_by_id.get(chunk_id, {})

            fused_results[chunk_id] = {
                "chunk_id": chunk_id,
                "content": chunk.get("content", ""),
                "title": chunk.get("metadata", {}).get("title", ""),
                "url": chunk.get("metadata", {}).get("url", ""),
                "source": chunk.get("metadata", {}).get("source", ""),
                "bm25_rank": None,
                "vector_rank": None,
                "bm25_score": None,
                "distance": None,
                "similarity": None,
                "hybrid_score": 0.0
            }

        fused_results[chunk_id]["hybrid_score"] += (
            1 / (RRF_K + rank)
        )

        fused_results[chunk_id][f"{method}_rank"] = rank

    # Add BM25 rankings
    for rank, index in enumerate(bm25_indices, start=1):
        chunk = chunks[index]
        chunk_id = chunk["chunk_id"]

        add_result(chunk_id, rank, "bm25")

        fused_results[chunk_id]["bm25_score"] = round(
            float(bm25_scores[index]), 4
        )

    # Add vector rankings
    vector_ids = vector_results["ids"][0]
    vector_distances = vector_results["distances"][0]

    for rank, chunk_id in enumerate(vector_ids, start=1):
        add_result(chunk_id, rank, "vector")

        distance = float(vector_distances[rank - 1])

        fused_results[chunk_id]["distance"] = round(distance, 4)
        fused_results[chunk_id]["similarity"] = round(
            1 - distance, 4
        )

    # 4. Sort by the fused score
    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

    final_results = ranked_results[:top_k]

    return {
        "question": question,
        "retrieved_count": len(final_results),
        "results": final_results
    }



LABEL_CONCEPTS = {
    "clean": "Python code correctness and best practices",
    "syntax_error": "Python SyntaxError invalid syntax missing colon indentation parsing",
    "name_error": "Python NameError undefined variable name scope",
    "type_error": "Python TypeError incompatible operand types type conversion",
    "index_key_error": "Python IndexError list index out of range sequence length valid indices",
    "logic_bug": "Python logical error incorrect condition comparison return value",
}



def retrieve_for_detection(
    code: str,
    detection: dict,
    question: str = None,
    top_k: int = 5,
    candidate_k: int = 20
) -> dict:
    """
    Enrich the hybrid retrieval query using the defect detector output.
    """

    if not isinstance(code, str) or not code.strip():
        raise ValueError("Code cannot be empty.")

    if not isinstance(detection, dict):
        raise ValueError("Detection must be a dictionary.")

    label = detection.get("predicted_label")

    if label not in LABEL_CONCEPTS:
        raise ValueError(f"Unknown predicted label: {label}")

    suspected_lines = detection.get("suspected_lines", [])

    line_context = ""
    if suspected_lines:
        code_lines = code.splitlines()
        selected_lines = []

        for line_number in suspected_lines:
            if isinstance(line_number, int) and 1 <= line_number <= len(code_lines):
                selected_lines.append(
                    f"Line {line_number}: {code_lines[line_number - 1]}"
                )

        line_context = "\n".join(selected_lines)

<<<<<<< HEAD
        query_parts = [
=======
    query_parts = [
>>>>>>> origin/ai-project
        LABEL_CONCEPTS[label],
        code
    ]

    if question and question.strip():
        query_parts.append(question)

    if line_context:
        query_parts.append(line_context)

    enriched_query = "\n".join(query_parts)

    retrieval_result = retrieve_hybrid(
        question=enriched_query,
        top_k=top_k,
        candidate_k=candidate_k
    )

    retrieval_result["original_question"] = question
    retrieval_result["predicted_label"] = label

    return retrieval_result
