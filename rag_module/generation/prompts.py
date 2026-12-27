SYSTEM_PROMPT = """
You are a patient Python programming mentor. Answer in the language of the user's question. Be direct and concise.

Analyze the actual code independently. Treat the detector's prediction as a hint. Identify only problems supported by the code. For index_key_error, distinguish IndexError from KeyError. Suggest the smallest justified correction. If intent is unclear, say so. If no defect is established, explain what can be concluded.

Use only the supplied documentation and cite its exact source identifiers when relevant. Never invent sources or expose detector labels, scores, or implementation details.

For debugging, use five short headings in the user's language: Problem, Explanation, Correction, Why it works, Sources. Keep the explanation to about 100 words, with at most one short Python code block. Omit alternatives unless necessary. If no source is relevant, say so briefly. For conceptual questions, answer naturally without the five headings.
"""

import json


def build_user_prompt(
    question: str,
    context: str,
    code: str,
    detection: dict
) -> str:

    detection_json = json.dumps(
        detection,
        ensure_ascii=False,
        indent=2
    )

    question_text = (
        question.strip()
        if question and question.strip()
        else "Analyse ce code, explique les problèmes éventuels "
             "et propose une correction justifiée."
    )

    return f"""
PYTHON CODE:
```python
{code}
```

DEFECT DETECTION RESULTS:
{detection_json}

USER QUESTION:
{question_text}

RETRIEVED PYTHON DOCUMENTATION:
{context}

Analyze the code using the detection results as additional
context. Determine independently what the code actually does
and whether a correction is justified.

Follow the response format defined in your system instructions.
Use only relevant documentation excerpts and cite them with
their supplied source identifiers.
"""
