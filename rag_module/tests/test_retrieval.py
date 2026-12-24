import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from retrieval.retriever import retrieve_context


def main():

    questions = [
        "What is an IndexError in Python?",
        "How can I handle an IndexError in Python?",
        "Why does accessing an invalid list index raise an error?",
        "How do I catch exceptions using try and except?"
    ]

    for question in questions:

        result = retrieve_context(question, top_k=5)

        print("\n" + "=" * 80)
        print("QUESTION:", question)
        print("Retrieved:", result["retrieved_count"])

        for index, chunk in enumerate(result["results"], start=1):

            print(f"\n--- RESULT {index} ---")
            print("Title:", chunk["title"])
            print("Distance:", chunk["distance"])
            print("Similarity:", chunk["similarity"])
            print("URL:", chunk["url"])
            print("Content:")
            print(chunk["content"][:350])


if __name__ == "__main__":
    main()
