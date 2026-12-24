
from retrieval.hybrid_retriever import retrieve_hybrid
from generation.llm_generator import generate_answer


def main():
    question = """
    Explain why this Python code raises an IndexError
    and suggest a correction:

    numbers = [10, 20, 30, 40, 50]
    print(numbers[10])
    """

    print("\n1. Retrieving relevant documentation...")

    retrieved_context = retrieve_hybrid(
        question=question,
        top_k=5
    )

    print(
        f"Retrieved chunks: {retrieved_context['retrieved_count']}"
    )
    print("\nRETRIEVED DOCUMENTS")
    print("=" * 60)

    for i, chunk in enumerate(retrieved_context["results"], start=1):
        print(f"\n[{i}] {chunk['title']}")
        print(f"URL: {chunk['url']}")
        print(f"Hybrid score: {chunk['hybrid_score']}")
        print(f"Content: {chunk['content'][:500]}")

    print("\n2. Generating answer with Ollama...")

    result = generate_answer(
        question=question,
        retrieved_context=retrieved_context
    )

    print("\n" + "=" * 60)
    print("AI PROGRAMMING MENTOR - RESPONSE")
    print("=" * 60)

    print(result["answer"])

    print("\n" + "=" * 60)
    print("DOCUMENTATION SOURCES")
    print("=" * 60)

    for source in result["sources"]:
        print(f"- {source['title']}")
        print(f"  {source['url']}")


if __name__ == "__main__":
    main()
