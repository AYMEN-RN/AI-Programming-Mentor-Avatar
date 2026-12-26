import os
import requests

from generation.prompts import SYSTEM_PROMPT, build_user_prompt


MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")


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

    # Use requests to call Ollama API directly (no binary dependency)
    try:
        response = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_ctx": 2048
                }
            },
            timeout=180
        )
        if not response.ok:
            detail = response.text
            try:
                detail = response.json().get("error", detail)
            except Exception:
                pass
            raise RuntimeError(f"Ollama API error ({response.status_code}): {detail}")
        result = response.json()
        answer = result["message"]["content"]
    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(f"Cannot connect to Ollama at {OLLAMA_HOST}. Make sure Ollama is running.") from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(f"Ollama request timed out after 180 seconds.") from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Ollama API error: {exc}") from exc
    except KeyError as exc:
        raise RuntimeError(f"Unexpected Ollama response format: {exc}") from exc

    cited_sources = [
        source for source in sources
        if f"[{source['id']}]" in answer or source["id"] in answer
    ]
    if not cited_sources and sources:
        cited_sources = sources[:3]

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
