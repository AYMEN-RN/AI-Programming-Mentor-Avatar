import ollama

from generation.prompts import SYSTEM_PROMPT, build_user_prompt


MODEL_NAME = "llama3.2:latest"


def generate_answer(question: str, retrieved_context: dict) -> dict:
    """
    Generate a pedagogical answer using Ollama and retrieved documents.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    results = retrieved_context.get("results", [])

    if not results:
        return {
            "question": question,
            "answer": (
                "I could not find relevant Python documentation "
                "to answer this question."
            ),
            "sources": []
        }

    context_parts = []
    sources = []

    for index, chunk in enumerate(results, start=1):
        title = chunk.get("title", "Unknown")
        url = chunk.get("url", "")
        content = chunk.get("content", "")

        context_parts.append(
            f"""
[Document {index}]
Title: {title}
URL: {url}
Content:
{content}
"""
        )

        if url and not any(source["url"] == url for source in sources):
            sources.append({
                "title": title,
                "url": url
            })

    context = "\n".join(context_parts)

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": build_user_prompt(question, context)
            }
        ],
        options={
            "temperature": 0.2
        }
    )

    return {
        "question": question,
        "answer": response["message"]["content"],
        "sources": sources,
        "model": MODEL_NAME
    }
