"""Shared helpers for local Ollama calls and LLM code-block extraction."""

from __future__ import annotations

import os
import re

import requests

_FENCE_RE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\r?\n?(.*?)```", re.DOTALL)
_UNCLOSED_FENCE_RE = re.compile(
    r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\r?\n?(.*)$", re.DOTALL
)
_CODE_LINE_RE = re.compile(
    r"^\s*(?:def |async\s+def |class |import |from |@|#|if __name__|"
    r"[A-Za-z_]\w*\s*(?:=|\())"
)
_TRAILING_PROSE_RE = re.compile(
    r"^(?:this |that |here |note\b|explanation\b|the corrected|i hope|let me|"
    r"above |below |the code )",
    re.IGNORECASE,
)


def get_ollama_config() -> tuple[str, str, int]:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
    timeout = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
    return host, model, timeout


def call_ollama_chat(
    messages: list[dict[str, str]],
    *,
    num_predict: int = 512,
    temperature: float = 0.1,
    timeout: int | None = None,
) -> str:
    """POST /api/chat to Ollama and return the assistant message content."""
    host, model, default_timeout = get_ollama_config()
    request_timeout = max(5, int(timeout or default_timeout))
    try:
        response = requests.post(
            f"{host}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_ctx": 4096,
                    "num_predict": num_predict,
                },
            },
            timeout=(5, request_timeout),
        )
    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            f"Cannot connect to Ollama at {host}. Make sure Ollama is running."
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            f"Ollama request timed out after {request_timeout} seconds."
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Ollama API error: {exc}") from exc

    if not response.ok:
        detail = response.text
        try:
            detail = response.json().get("error", detail)
        except Exception:
            pass
        raise RuntimeError(f"Ollama API error ({response.status_code}): {detail}")

    try:
        return response.json()["message"]["content"]
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(f"Unexpected Ollama response format: {exc}") from exc


def extract_fenced_blocks(text: str) -> list[tuple[str, str]]:
    """Return (language, content) pairs for Markdown fenced blocks."""
    if not text:
        return []
    blocks = [
        ((match.group(1) or "").strip().lower(), match.group(2).strip("\n"))
        for match in _FENCE_RE.finditer(text)
        if match.group(2).strip()
    ]
    if blocks:
        return blocks
    unclosed = _UNCLOSED_FENCE_RE.search(text)
    if unclosed and unclosed.group(2).strip():
        return [((unclosed.group(1) or "").strip().lower(), unclosed.group(2).strip("\n"))]
    return []


def strip_prose_wrapper(text: str) -> str:
    """Remove leading/trailing prose around a code snippet returned without fences."""
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    start = None
    for index, line in enumerate(lines):
        if _CODE_LINE_RE.match(line):
            start = index
            break
    if start is None:
        return (text or "").strip("\n")

    end = len(lines)
    while end > start + 1:
        candidate = lines[end - 1].strip()
        if not candidate:
            end -= 1
            continue
        if _TRAILING_PROSE_RE.match(candidate):
            end -= 1
            continue
        break
    return "\n".join(lines[start:end]).strip("\n")


def candidate_code_blocks(text: str) -> list[str]:
    """Extract ordered code candidates from an LLM answer."""
    blocks = extract_fenced_blocks(text)
    preferred_langs = {"python", "py", "python3", "pytest", ""}
    preferred = [code for lang, code in blocks if lang in preferred_langs]
    others = [code for lang, code in blocks if lang not in preferred_langs]
    ordered = preferred + others
    if not ordered and text and text.strip():
        ordered = [text]
    return [strip_prose_wrapper(code) for code in ordered if code and code.strip()]
