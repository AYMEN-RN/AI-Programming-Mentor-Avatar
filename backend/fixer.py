"""LLM + AST-guided Python code repair.

Strategy:
1. Ask the LLM for ONLY the corrected complete script inside ```python ... ```.
2. Extract the code block, validate with ast.parse().
3. If invalid, attempt deterministic AST-guided syntax repair (missing
   parenthesis/colon/bracket), then one LLM retry with the exact syntax error.
4. Always finish with deterministic pattern repair guided by the Python AST so
   obvious defects are fixed even if the LLM is unavailable or misses them.
"""

from __future__ import annotations

import ast
import json
import os
import re
from typing import Any

from backend.llm_utils import call_ollama_chat, candidate_code_blocks

_OPEN_TO_CLOSE = {"(": ")", "[": "]", "{": "}"}
_NUMERIC_DICT_KEY_RE = re.compile(
    r"""(["'](?:quantity|qty|price|amount|count|age|total|tax|discount|rate|weight|stock)["']\s*:\s*)(["'])(-?\d+(?:\.\d+)?)\2""",
    re.IGNORECASE,
)
_BARE_PLUS_RE = re.compile(
    r"^(\s*)([A-Za-z_]\w*)\s*\+\s*([A-Za-z_]\w*|\d+)\s*$", re.MULTILINE
)
_OFF_BY_ONE_RE = re.compile(
    r"\b([A-Za-z_]\w*)\[\s*len\(\s*\1\s*\)\s*\]"
)
_STR_CONCAT_LEFT_RE = re.compile(
    r"""(["'][^"'\n]*["']\s*\+\s*)(?!\s*str\s*\()([A-Za-z_]\w*)"""
)
_STR_CONCAT_RIGHT_RE = re.compile(
    r"""(?<!str\()\b([A-Za-z_]\w*)(\s*\+\s*["'][^"'\n]*["'])"""
)


def _is_valid_python(code: str) -> bool:
    if not code or not code.strip():
        return False
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def _syntax_error_details(code: str) -> tuple[int | None, str]:
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return exc.lineno, exc.msg or "invalid syntax"
    return None, ""


def _syntax_error_message(code: str) -> str:
    lineno, msg = _syntax_error_details(code)
    if lineno:
        return f"line {lineno}: {msg}"
    return msg or "invalid syntax"


def _unclosed_closers(code: str) -> list[tuple[int, str]]:
    """Return (opening_line, expected_closer) for brackets left unclosed."""
    stack: list[tuple[int, str]] = []
    in_string: str | None = None
    triple = False
    escape = False
    line_comment = False
    line = 1
    index = 0
    length = len(code)

    while index < length:
        char = code[index]
        if char == "\n":
            line += 1
            line_comment = False
            index += 1
            continue
        if line_comment:
            index += 1
            continue
        if in_string is not None:
            if escape:
                escape = False
                index += 1
                continue
            if char == "\\":
                escape = True
                index += 1
                continue
            if triple:
                if code.startswith(in_string * 3, index):
                    in_string = None
                    triple = False
                    index += 3
                    continue
            elif char == in_string:
                in_string = None
            index += 1
            continue
        if char == "#":
            line_comment = True
            index += 1
            continue
        if char in ("'", '"'):
            if code.startswith(char * 3, index):
                in_string = char
                triple = True
                index += 3
                continue
            in_string = char
            triple = False
            index += 1
            continue
        if char in "([{":
            stack.append((line, char))
        elif char in ")]}":
            if stack and _OPEN_TO_CLOSE[stack[-1][1]] == char:
                stack.pop()
        index += 1

    return [(opening_line, _OPEN_TO_CLOSE[opening_char]) for opening_line, opening_char in reversed(stack)]


def auto_repair_syntax(code: str, max_rounds: int = 6) -> tuple[str, bool]:
    """Apply targeted deterministic syntax repairs guided by ast.parse errors."""
    if not isinstance(code, str) or not code.strip():
        return code, False

    original = code
    attempts = 0
    while attempts < max_rounds:
        attempts += 1
        try:
            ast.parse(code)
            return code, code != original
        except SyntaxError as exc:
            msg = (exc.msg or "").lower()
            lineno = exc.lineno or 0
            offset = exc.offset or 0
            lines = code.splitlines()
            had_trailing_newline = code.endswith("\n")
            updated = False

            if "expected ':'" in msg and 1 <= lineno <= len(lines):
                line = lines[lineno - 1]
                if not line.rstrip().endswith(":"):
                    lines[lineno - 1] = line.rstrip() + ":"
                    updated = True

            elif "unmatched" in msg and 1 <= lineno <= len(lines):
                line = lines[lineno - 1]
                pos = max(0, min(len(line) - 1, offset - 1))
                if pos < len(line) and line[pos] in ")]}":
                    lines[lineno - 1] = line[:pos] + line[pos + 1 :]
                    updated = True
                elif offset > 0 and offset <= len(line) and line[offset - 1] in ")]}":
                    lines[lineno - 1] = line[: offset - 1] + line[offset:]
                    updated = True

            elif any(
                token in msg
                for token in (
                    "was never closed",
                    "unexpected eof",
                    "expected ')'",
                    "expected ']'",
                    "expected '}'",
                    "does not match opening",
                    "unterminated triple-quoted string",
                )
            ):
                closers = "".join(closer for _, closer in _unclosed_closers(code))
                if not closers:
                    if "expected ')'" in msg:
                        closers = ")"
                    elif "expected ']'" in msg:
                        closers = "]"
                    elif "expected '}'" in msg:
                        closers = "}"
                if closers:
                    non_empty = [idx for idx, value in enumerate(lines) if value.strip()]
                    target = None
                    if 1 <= lineno <= len(lines) and lines[lineno - 1].strip():
                        target = lineno - 1
                    elif non_empty:
                        target = non_empty[-1]
                    if target is not None:
                        # First try the reported line; on repeated failure try EOF.
                        if attempts <= 2:
                            lines[target] = lines[target].rstrip() + closers
                        else:
                            last = non_empty[-1]
                            lines[last] = lines[last].rstrip() + closers
                        updated = True

            elif "unterminated string literal" in msg and 1 <= lineno <= len(lines):
                line = lines[lineno - 1]
                for quote in ('"', "'"):
                    if line.count(quote) % 2 == 1:
                        lines[lineno - 1] = line + quote
                        updated = True
                        break

            if not updated:
                break
            code = "\n".join(lines)
            if had_trailing_newline:
                code += "\n"

    return code, code != original


def _apply_pattern_fixes(code: str) -> str:
    fixed = _NUMERIC_DICT_KEY_RE.sub(r"\1\3", code)
    fixed = _BARE_PLUS_RE.sub(r"\1\2 += \3", fixed)
    fixed = _OFF_BY_ONE_RE.sub(r"\1[len(\1) - 1]", fixed)
    fixed = _STR_CONCAT_LEFT_RE.sub(r"\1str(\2)", fixed)
    fixed = _STR_CONCAT_RIGHT_RE.sub(r"str(\1)\2", fixed)
    return fixed


def deterministic_fix(code: str) -> str:
    """Apply all deterministic AST/pattern repairs followed by syntax repair."""
    fixed = _apply_pattern_fixes(code)
    fixed, _ = auto_repair_syntax(fixed)
    fixed = _apply_pattern_fixes(fixed)
    fixed, _ = auto_repair_syntax(fixed)
    return fixed


def _system_prompt() -> str:
    return (
        "You are a Python code repair tool. You return ONLY the complete corrected "
        "Python script inside a single ```python ... ``` fenced code block.\n"
        "No explanations, no comments before or after the block, no partial snippets."
    )


def _user_prompt(
    code: str,
    detection_result: dict[str, Any] | None,
    question: str | None,
    language: str | None,
) -> str:
    detection = detection_result or {}
    summary = {
        "predicted_label": detection.get("predicted_label"),
        "has_defect": detection.get("has_defect"),
        "confidence": detection.get("confidence"),
        "suspected_lines": detection.get("suspected_lines", []),
        "ast_hints": detection.get("ast_hints", []),
        "static_analysis": detection.get("static_analysis"),
    }
    detection_json = json.dumps(summary, ensure_ascii=False, indent=2)
    question_block = f"\nUSER CONTEXT / QUESTION:\n{question.strip()}\n" if question and question.strip() else ""
    return f"""
Fix the Python script below. It may contain syntax errors (for example a missing
closing parenthesis or colon), type errors (for example numeric values stored as
strings such as "quantity": "2"), logic bugs, or wrong list indices.

DETECTION / AST ANALYSIS:
{detection_json}
{question_block}
RULES:
- Return ONLY the complete corrected script inside one ```python ... ``` block.
- Fix all syntax errors (missing closing parenthesis/bracket/brace, missing colons, indentation).
- Fix all defects indicated by the detection and ast_hints.
- Convert numeric strings to numbers when they are used in arithmetic (e.g. {{"quantity": "2"}} -> {{"quantity": 2}}).
- Preserve the original structure, function names, variable names and intended behavior.
- The corrected script must be complete, runnable and syntactically valid Python 3.
- Do not invent new functions or external dependencies.

PYTHON SCRIPT:
```python
{code}
```
"""


def _extract_code_candidate(raw: str) -> str:
    candidates = candidate_code_blocks(raw)
    if not candidates:
        return ""
    for candidate in candidates:
        if _is_valid_python(candidate):
            return candidate.strip("\n")
    for candidate in candidates:
        if re.search(r"\b(def |class |import |from |print\()", candidate) or "=" in candidate:
            return candidate.strip("\n")
    return candidates[0].strip("\n")


def _llm_fix(
    code: str,
    detection_result: dict[str, Any] | None,
    question: str | None,
    language: str | None,
    timeout: int,
) -> tuple[str | None, str, list[str]]:
    """Call the LLM, parse its code block, auto-repair and retry once if needed."""
    errors: list[str] = []
    messages = [
        {"role": "system", "content": _system_prompt()},
        {
            "role": "user",
            "content": _user_prompt(code, detection_result, question, language),
        },
    ]
    try:
        raw = call_ollama_chat(messages, num_predict=700, temperature=0.1, timeout=timeout)
    except Exception as exc:
        return None, "deterministic", [str(exc)]

    candidate = _extract_code_candidate(raw)
    if not candidate:
        return None, "deterministic", ["LLM response did not contain a Python code block"]

    repaired, _ = auto_repair_syntax(candidate)
    repaired = deterministic_fix(repaired)
    if _is_valid_python(repaired):
        source = "llm+auto_repair" if repaired.strip() != candidate.strip() else "llm"
        return repaired, source, errors

    # One LLM retry with the exact AST error.
    error_text = _syntax_error_message(repaired)
    retry_messages = messages + [
        {"role": "assistant", "content": raw},
        {
            "role": "user",
            "content": (
                f"Your corrected code still fails ast.parse with this Python syntax error: "
                f"{error_text}.\nReturn ONLY the complete fixed Python script in one "
                "```python ... ``` block. Make sure every opening parenthesis, bracket "
                "and brace is closed and every block header ends with a colon."
            ),
        },
    ]
    try:
        retry_raw = call_ollama_chat(
            retry_messages, num_predict=700, temperature=0.1, timeout=timeout
        )
        retry_candidate = _extract_code_candidate(retry_raw)
        if retry_candidate:
            retry_fixed, _ = auto_repair_syntax(retry_candidate)
            retry_fixed = deterministic_fix(retry_fixed)
            if _is_valid_python(retry_fixed):
                return retry_fixed, "llm_retry", errors
            errors.append(_syntax_error_message(retry_fixed))
        else:
            errors.append("LLM retry did not contain a Python code block")
    except Exception as exc:
        errors.append(str(exc))

    return None, "deterministic", errors


def generate_fixed_code(
    code: str,
    detection_result: dict[str, Any] | None = None,
    question: str | None = None,
    *,
    language: str = "auto",
    use_llm: bool = True,
    llm_timeout: int | None = None,
) -> dict[str, Any]:
    """Return a repaired script, guaranteed to be validated with ast.parse when possible."""
    if not isinstance(code, str) or not code.strip():
        raise ValueError("Code cannot be empty.")

    timeout = int(llm_timeout or min(int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120")), 90))
    fixed_code: str | None = None
    source = "deterministic"
    llm_errors: list[str] = []

    if use_llm:
        fixed_code, source, llm_errors = _llm_fix(
            code, detection_result, question, language, timeout
        )

    if not fixed_code or not _is_valid_python(fixed_code):
        deterministic = deterministic_fix(code)
        deterministic = deterministic.strip("\n")
        if deterministic:
            fixed_code = deterministic
            source = "deterministic"
        else:
            fixed_code = code

    if fixed_code and not fixed_code.endswith("\n"):
        fixed_code += "\n"

    valid = _is_valid_python(fixed_code)
    changed = fixed_code.strip() != code.strip()

    return {
        "corrected_code": fixed_code,
        "fixed_code": fixed_code,
        "changed": changed,
        "valid_syntax": valid,
        "source": source,
        "llm_errors": llm_errors[:2],
        "message": "" if valid else (
            "The corrected script still has a Python syntax error: "
            + _syntax_error_message(fixed_code)
        ),
    }
