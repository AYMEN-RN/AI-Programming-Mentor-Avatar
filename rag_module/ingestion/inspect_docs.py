
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "data" / "raw" / "python_docs.jsonl"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "preview"


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        documents = [json.loads(line) for line in file if line.strip()]

    combined_file = OUTPUT_DIR / "all_documents.txt"

    with combined_file.open("w", encoding="utf-8") as output:
        for index, doc in enumerate(documents, start=1):
            title = doc["title"]
            content = doc["content"]

            # Save each document separately.
            safe_name = f"document_{index}.txt"
            individual_file = OUTPUT_DIR / safe_name

            with individual_file.open("w", encoding="utf-8") as f:
                f.write(f"TITLE: {title}\n")
                f.write(f"URL: {doc['url']}\n")
                f.write("=" * 80 + "\n\n")
                f.write(content)

            # Also append it to the combined file.
            output.write(f"\n\n{'=' * 80}\n")
            output.write(f"DOCUMENT {index}: {title}\n")
            output.write(f"URL: {doc['url']}\n")
            output.write("=" * 80 + "\n\n")
            output.write(content)

            print(f"\nDocument {index}: {title}")
            print(f"Characters: {len(content)}")
            print(f"Saved: {individual_file}")

    print("\nTotal documents:", len(documents))
    print("Combined file:", combined_file)


if __name__ == "__main__":
    main()
