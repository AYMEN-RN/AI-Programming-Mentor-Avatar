
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parents[1]
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "chroma_db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "python_documentation"

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

client = chromadb.PersistentClient(
    path=str(VECTORSTORE_DIR)
)

collection = client.get_collection(
    name=COLLECTION_NAME
)


def retrieve_context(question: str, top_k: int = 5) -> dict:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    collection_size = collection.count()

    if collection_size == 0:
        return {
            "question": question,
            "retrieved_count": 0,
            "results": []
        }

    question_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(top_k, collection_size),
        include=["documents", "metadatas", "distances"]
    )

    retrieved_chunks = []

    for i, chunk_id in enumerate(results["ids"][0]):

        metadata = results["metadatas"][0][i] or {}
        distance = results["distances"][0][i]

        retrieved_chunks.append({
            "chunk_id": chunk_id,
            "content": results["documents"][0][i],
            "title": metadata.get("title", "Unknown"),
            "url": metadata.get("url", ""),
            "source": metadata.get("source", ""),
            "distance": round(distance, 4),
            "similarity": round(1 - distance, 4)
        })

    return {
        "question": question,
        "retrieved_count": len(retrieved_chunks),
        "results": retrieved_chunks
    }
