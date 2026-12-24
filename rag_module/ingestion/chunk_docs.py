import json
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "data" / "raw" / "python_docs.jsonl"
OUTPUT_DIR = BASE_DIR / "data" / "processed"
OUTPUT_FILE = OUTPUT_DIR / "python_chunks.jsonl"

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        documents = [json.loads(line) for line in file if line.strip()]

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
        add_start_index=True,
    )

    chunks = []

    for document in documents:
        metadata = {
            "title": document["title"],
            "url": document["url"],
            "source": document["source"],
        }

        split_documents = splitter.create_documents(
            texts=[document["content"]],
            metadatas=[metadata],
        )

        for index, chunk in enumerate(split_documents):
            chunks.append({
                "chunk_id": f"{len(chunks):05d}",
                "chunk_index": index,
                "content": chunk.page_content,
                "metadata": chunk.metadata,
            })

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"Documents originaux : {len(documents)}")
    print(f"Chunks générés : {len(chunks)}")
    print(f"Taille moyenne : {sum(len(c['content']) for c in chunks) // max(len(chunks), 1)} caractères")
    print(f"Fichier créé : {OUTPUT_FILE}")

    if chunks:
        print("\nExemple de chunk :")
        print("Titre :", chunks[0]["metadata"]["title"])
        print("URL :", chunks[0]["metadata"]["url"])
        print("Contenu :")
        print(chunks[0]["content"][:500])


if __name__ == "__main__":
    main()
