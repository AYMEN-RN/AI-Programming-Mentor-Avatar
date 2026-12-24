
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from retrieval.hybrid_retriever import retrieve_hybrid


def main():

    questions = [
        "What is an IndexError in Python?",
        "How can I handle an IndexError in Python?",
        "Why does accessing an invalid list index raise an error?",
        "How do I catch exceptions using try and except?"
    ]

    for question in questions:

        result = retrieve_hybrid(
            question,
            top_k=5,
            candidate_k=20
        )

        print("\n" + "=" * 90)
        print("QUESTION:", question)
        print("Retrieved:", result["retrieved_count"])

        for index, chunk in enumerate(result["results"], start=1):

            print(f"\n--- RESULT {index} ---")
            print("Title:", chunk["title"])
            print("Hybrid score:", round(chunk["hybrid_score"], 5))
            print("BM25 rank:", chunk["bm25_rank"])
            print("Vector rank:", chunk["vector_rank"])
            print("BM25 score:", chunk["bm25_score"])
            print("Vector similarity:", chunk["similarity"])
            print("URL:", chunk["url"])
            print("Content:")
            print(chunk["content"][:350])


if __name__ == "__main__":
    main()
