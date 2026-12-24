
import ollama

from generation.prompts import SYSTEM_PROMPT, build_user_prompt


MODEL_NAME = "llama3.2:latest"


def generate_answer(
    code: str,
    detection: dict,
    retrieved_context: dict,
    question: str = None
) -> dict:
    """
    Generate a pedagogical explanation using:
    - The original Python code
    - The defect detector output
    - Retrieved Python documentation
    """

    if not isinstance(code, str) or not code.strip():
        raise ValueError("Code cannot be empty.")

    if not isinstance(detection, dict):
        raise ValueError("Detection must be a dictionary.")

    results = retrieved_context.get("results", [])

    context_parts = []
    sources = []
    source_ids = {}

    for chunk in results:
        title = chunk.get("title", "Unknown")
        url = chunk.get("url", "")
        content = chunk.get("content", "")

        source_key = url or chunk.get("chunk_id") or title

        if source_key not in source_ids:
            source_id = f"Source {len(source_ids) + 1}"
            source_ids[source_key] = source_id

            sources.append({
                "id": source_id,
                "title": title,
                "url": url
            })

        source_id = source_ids[source_key]

        context_parts.append(
            f"""
[{source_id}]
Title: {title}
URL: {url}
Content:
{content}
"""
        )

    context = "\n".join(context_parts)

    if not context:
        context = "No relevant Python documentation was retrieved."

    user_question = question or (
        "Analyse mon code, explique le problème détecté "
        "et propose une correction si nécessaire."
    )

    user_prompt = build_user_prompt(
        question=user_question,
        context=context,
        code=code,
        detection=detection
    )

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        options={
            "temperature": 0.2
        }
    )

    answer = response["message"]["content"]

    cited_sources = [
        source for source in sources
        if f"[{source['id']}]" in answer
    ]

    return {
        "detection": {
            "has_defect": detection.get("has_defect"),
            "predicted_label": detection.get("predicted_label"),
            "confidence": detection.get("confidence"),
            "top_predictions": detection.get("top_predictions", []),
            "probabilities": detection.get("probabilities", {}),
            "suspected_lines": detection.get("suspected_lines", []),
            "truncated": detection.get("truncated", False)
        },
        "analysis": {
            "answer": answer
        },
        "sources": cited_sources,
        "model": MODEL_NAME
    
    }
