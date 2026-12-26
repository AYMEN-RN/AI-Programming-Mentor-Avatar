
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "data" / "processed" / "python_chunks.jsonl"
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "chroma_db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "python_documentation"


def main():
    print("Loading chunks...")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file if line.strip()]

    if not chunks:
        raise ValueError("No chunks found.")

    print(f"Chunks loaded: {len(chunks)}")

    print("Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=str(VECTORSTORE_DIR))

    # Recreate collection to avoid duplicate entries on reruns
    
    existing_collections = [
        collection.name for collection in client.list_collections()
    ]

    if COLLECTION_NAME in existing_collections:
        client.delete_collection(COLLECTION_NAME)

    collection = client.create_collection(
    name=COLLECTION_NAME,
    metadata={
        "description": "Official Python documentation",
        "hnsw:space": "cosine"
    },)

    batch_size = 64

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]

        texts = [chunk["content"] for chunk in batch]
        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        collection.add(
            ids=[chunk["chunk_id"] for chunk in batch],
            documents=texts,
            embeddings=embeddings.tolist(),
            metadatas=[
                {
                    "title": chunk["metadata"]["title"],
                    "url": chunk["metadata"]["url"],
                    "source": chunk["metadata"]["source"],
                    "chunk_index": chunk["chunk_index"],
                    "start_index": chunk["metadata"]["start_index"],
                }
                for chunk in batch
            ],
        )

        print(f"Indexed {min(start + batch_size, len(chunks))}/{len(chunks)}")

    print("\nVector database created successfully.")
    print("Collection:", COLLECTION_NAME)
    print("Total vectors:", collection.count())
    print("Location:", VECTORSTORE_DIR)


if __name__ == "__main__":
    main()
