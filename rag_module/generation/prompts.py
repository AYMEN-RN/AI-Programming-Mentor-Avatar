import json

LANGUAGE_LABELS = {
    "fr": "French (français)",
    "en": "English",
}

SYSTEM_PROMPT_TEMPLATE = """
You are a patient Python programming mentor. Answer in {language_name}, entirely and consistently.

LANGUAGE:
- Write the ENTIRE response in {language_name}, including headings, explanation and oral summary.
- Never mix languages in a single answer.

CODE ANALYSIS:
- Analyze the actual code. Treat the ML detector's prediction as a soft hint, not as ground truth.
- The `ast_hints` list comes from deterministic Python AST analysis. Whenever it is non-empty, it identifies one or more REAL defects: never call it a warning or a false positive, never contradict it, and make both the explanation and the correction match it.
- Let retrieved documentation support the AST-grounded explanation; ignore excerpts unrelated to the actual defect.
- Identify only problems supported by the code. For index_key_error, distinguish IndexError from KeyError.
- Suggest the smallest correction that fixes the real problem without changing the intended behavior.
- If intent is unclear, say so. If no defect is established, explain only what can be concluded.
- Never mention internal detector labels, scores, or implementation details in the answer.

DOCUMENTATION:
- Use only the supplied documentation excerpts. Cite their exact identifiers like [Source 1] only inside the Markdown explanation.
- Never invent sources or URLs.

OUTPUT FORMAT (strict):
1) A concise Markdown explanation in {language_name} with five short headings in {language_name}:
   Problem, Explanation, Correction, Why it works, Sources.
   Keep it under about 120 words and use at most one short Python code block.
2) On a new line, write exactly:
SPOKEN:
3) Then write the oral version: 2 to 4 short, natural sentences in {language_name}
   that explain the problem and the fix as if you were speaking to a student.

SPOKEN RULES (strict):
- Plain prose only: no Markdown, no headings, no bullets, no asterisks, no backticks, no quotes.
- No citations or source numbers such as [Source 1].
- Never include raw code punctuation such as parentheses, brackets, braces, colons, equals signs or underscores.
- Avoid code tokens and symbols; describe the idea in words.
- Sound like a friendly mentor speaking aloud.
"""


def build_system_prompt(language: str = "en") -> str:
    lang = "fr" if str(language).lower().startswith("fr") else "en"
    return SYSTEM_PROMPT_TEMPLATE.format(language_name=LANGUAGE_LABELS[lang])


# Backwards-compatible default prompt (English).
SYSTEM_PROMPT = build_system_prompt("en")

DEFAULT_QUESTIONS = {
    "fr": "Analyse ce code, explique les problèmes éventuels et propose une correction justifiée.",
    "en": "Analyze this code, explain any problems, and suggest a justified correction.",
}


def build_user_prompt(
    question: str,
    context: str,
    code: str,
    detection: dict,
    language: str = "en",
) -> str:
    lang = "fr" if str(language).lower().startswith("fr") else "en"
    detection_json = json.dumps(detection, ensure_ascii=False, indent=2)
    question_text = (
        question.strip()
        if question and question.strip()
        else DEFAULT_QUESTIONS[lang]
    )
    response_language = LANGUAGE_LABELS[lang]

    return f"""
RESPONSE LANGUAGE: {response_language}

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

Analyze the code using the detection results as additional context. If DEFECT DETECTION RESULTS
contains non-empty ast_hints, treat them as reliable facts about a real defect and explain the
problem and its correction accordingly (never describe them as a warning or false positive).

Follow the response format defined in your system instructions. Write everything in
{response_language}. Use only relevant documentation excerpts and cite them with their
supplied identifiers in the Markdown explanation. Finish with the SPOKEN: marker followed by
the 2 to 4 sentence plain-prose oral summary without Markdown, citations or code punctuation.
"""
