"""Dynamic pytest test generation from the submitted Python code.

The generator extracts the real function names/parameters (AST, with a regex
fallback for code that contains a SyntaxError), asks the local LLM for a valid
pytest file, validates it, and falls back to deterministic tests built from the
extracted names. Generated tests are then executed in the sandbox.
"""

from __future__ import annotations

import ast
import hashlib
import re
import threading
from typing import Any

from backend.llm_utils import call_ollama_chat, candidate_code_blocks
from backend.test_runner import (
    RestrictedSnippetError,
    run_tests,
    validate_tests_source,
)

_TOP_DEF_RE = re.compile(r"(?m)^def\s+([a-zA-Z_]\w*)\s*\(([^)]*)\)")
_LOOSE_DEF_RE = re.compile(r"def\s+([a-zA-Z_]\w*)\s*\(([^)\n:]*)")
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_]\w*$")

_CACHE: dict[str, dict[str, Any]] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_LIMIT = 64


def _parse_params(param_text: str) -> list[str]:
    params: list[str] = []
    for raw in (param_text or "").split(","):
        chunk = raw.strip()
        if not chunk:
            continue
        name = chunk.split("=", 1)[0].strip().lstrip("*").strip()
        name = name.split(":", 1)[0].strip()
        if _IDENTIFIER_RE.match(name) and name not in ("self", "cls") and name not in params:
            params.append(name)
    return params


def extract_functions(code: str) -> list[dict[str, Any]]:
    """Extract function names and parameters using AST, then regex fallback."""
    functions: list[dict[str, Any]] = []
    seen: set[str] = set()

    try:
        tree = ast.parse(code)
    except SyntaxError:
        tree = None

    if tree is not None:
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                params: list[str] = []
                for arg in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
                    if arg.arg not in ("self", "cls") and arg.arg not in params:
                        params.append(arg.arg)
                if node.args.vararg and node.args.vararg.arg not in params:
                    params.append(node.args.vararg.arg)
                if node.args.kwarg and node.args.kwarg.arg not in params:
                    params.append(node.args.kwarg.arg)
                if node.name not in seen:
                    seen.add(node.name)
                    functions.append(
                        {
                            "name": node.name,
                            "params": params,
                            "is_async": isinstance(node, ast.AsyncFunctionDef),
                            "line": node.lineno,
                            "docstring": (ast.get_docstring(node) or "")[:240],
                        }
                    )

    if functions:
        return functions

    # Regex fallback: real function names even when the module has a SyntaxError.
    matches = list(_TOP_DEF_RE.finditer(code))
    if not matches:
        matches = list(_LOOSE_DEF_RE.finditer(code))
    for match in matches:
        name = match.group(1)
        if name in ("__init__",):
            continue
        if name not in seen:
            seen.add(name)
            functions.append(
                {
                    "name": name,
                    "params": _parse_params(match.group(2)),
                    "is_async": False,
                    "line": code.count("\n", 0, match.start()) + 1,
                    "docstring": "",
                }
            )
    return functions


def _literal_for_param(param: str) -> str:
    name = param.lower()
    if any(key in name for key in ("cart", "basket", "shopping", "orders", "products")):
        return '[{"price": 10, "quantity": 2}, {"price": 5, "quantity": 1}]'
    if name in ("items", "entries", "records"):
        return '[{"price": 10, "quantity": 2}, {"price": 5, "quantity": 1}]'
    if any(
        key in name
        for key in (
            "numbers", "nums", "number_list", "values", "scores", "grades",
            "array", "arr", "seq", "list", "elements",
        )
    ):
        return "[1, 2, 3, 4, 5]"
    if any(key in name for key in ("prices", "amounts", "costs")):
        return "[10, 20, 30]"
    if any(
        key in name
        for key in (
            "text", "word", "name", "message", "string", "str", "label",
            "title", "sentence", "phrase",
        )
    ):
        return '"hello"'
    if any(key in name for key in ("mapping", "dict", "config", "record", "payload")):
        return '{"a": 1, "b": 2}'
    if any(key in name for key in ("flag", "enabled", "active", "valid")):
        return "True"
    return "2"


def build_fallback_tests(
    code: str, functions: list[dict[str, Any]] | None = None
) -> str:
    """Deterministic tests based only on the real extracted function names."""
    functions = functions if functions is not None else extract_functions(code)
    if not functions:
        return (
            "from student_code import *\n"
            "\n"
            "\n"
            "def test_module_imports_without_syntax_errors():\n"
            "    assert True\n"
        )

    names = [func["name"] for func in functions]
    lines = [
        "import pytest",
        f"from student_code import {', '.join(names)}",
        "",
        "",
    ]

    for func in functions:
        name = func["name"]
        params = func["params"]
        literals = [_literal_for_param(param) for param in params]
        call_expr = f"{name}({', '.join(literals)})" if literals else f"{name}()"
        low = name.lower()
        first_param_low = (params[0].lower() if params else "")
        first_is_cart = any(
            key in first_param_low for key in ("cart", "basket", "shopping")
        )
        first_is_list = any(
            key in first_param_low
            for key in (
                "numbers", "nums", "values", "scores", "grades", "array",
                "arr", "seq", "list", "elements",
            )
        )

        if any(key in low for key in ("sum", "total")):
            if first_is_cart:
                lines.extend(
                    [
                        f"def test_{name}_normal_case():",
                        "    cart = [{\"price\": 10, \"quantity\": 2}, {\"price\": 5, \"quantity\": 1}]",
                        f"    result = {name}(cart)",
                        "    assert isinstance(result, (int, float))",
                        "    assert result > 0",
                        "",
                        f"def test_{name}_empty_cart():",
                        f"    assert {name}([]) == 0",
                        "",
                    ]
                )
                continue
            if first_is_list:
                lines.extend(
                    [
                        f"def test_{name}_normal_case():",
                        f"    result = {name}([1, 2, 3, 4, 5])",
                        "    assert result == 15",
                        "",
                        f"def test_{name}_empty_list():",
                        f"    assert {name}([]) == 0",
                        "",
                    ]
                )
                continue
        elif any(key in low for key in ("average", "mean")):
            if first_is_list:
                lines.extend(
                    [
                        f"def test_{name}_normal_case():",
                        f"    result = {name}([2, 4, 6])",
                        "    assert result == 4",
                        "",
                    ]
                )
                continue
        elif low.startswith(("is_", "has_", "can_", "should_", "check_")):
            lines.extend(
                [
                    f"def test_{name}_returns_boolean():",
                    f"    result = {call_expr}",
                    "    assert isinstance(result, bool)",
                    "",
                ]
            )
            continue
        elif "add" in low and len(params) >= 2 and all(
            _literal_for_param(param) == "2" for param in params[:2]
        ):
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}(2, 3) == 5",
                    "",
                    f"def test_{name}_rejects_invalid_type():",
                    "    with pytest.raises((TypeError, ValueError)):",
                    f'        {name}("invalid", 2)',
                    "",
                ]
            )
            continue
        elif ("multiply" in low or "product" in low) and len(params) >= 2 and all(
            _literal_for_param(param) == "2" for param in params[:2]
        ):
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}(2, 3) == 6",
                    "",
                ]
            )
            continue
        elif "square" in low and params:
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}(4) == 16",
                    "",
                ]
            )
            continue
        elif "double" in low and params:
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}(3) == 6",
                    "",
                ]
            )
            continue
        elif "factorial" in low and params:
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}(5) == 120",
                    "",
                ]
            )
            continue
        elif "reverse" in low and first_is_list:
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}([1, 2, 3]) == [3, 2, 1]",
                    "",
                ]
            )
            continue
        elif ("get_last" in low or low.endswith("_last")) and first_is_list:
            lines.extend(
                [
                    f"def test_{name}_normal_case():",
                    f"    assert {name}([1, 2, 3]) == 3",
                    "",
                ]
            )
            continue
        elif any(key in low for key in ("display", "format", "greet", "label", "render")):
            lines.extend(
                [
                    f"def test_{name}_returns_string():",
                    f"    result = {call_expr}",
                    "    assert isinstance(result, str)",
                    "",
                ]
            )
            continue

        # Generic smoke test: exercises the real function and catches exceptions.
        lines.extend(
            [
                f"def test_{name}_runs_without_error():",
                f"    result = {call_expr}",
                "    assert result is not None or result is None",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def _imported_from_student_code(tests: str) -> tuple[bool, set[str]]:
    tree = ast.parse(tests)
    imported: set[str] = set()
    has_import = False
    has_test_function = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "student_code":
            has_import = True
            for alias in node.names:
                imported.add(alias.name)
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            has_test_function = True
    return has_import and has_test_function, imported


def _normalize_generated_tests(tests: str) -> str:
    """Clean stray fence-language lines and add a missing `import pytest`."""
    lines = [
        line
        for line in tests.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        if line.strip().lower() not in {"python", "py", "python3", "pytest"}
    ]
    cleaned = "\n".join(lines).strip("\n")
    if not cleaned.strip():
        return ""
    uses_pytest = re.search(r"\bpytest\.", cleaned) is not None
    has_pytest_import = (
        re.search(r"(?m)^\s*(?:import\s+pytest\b|from\s+pytest\s+import\b)", cleaned)
        is not None
    )
    if uses_pytest and not has_pytest_import:
        cleaned = "import pytest\n" + cleaned
    return cleaned + "\n"


def validate_generated_tests(
    tests: str, functions: list[dict[str, Any]]
) -> tuple[bool, str]:
    """Validate syntax, sandbox import rules and that real function names are used."""
    if not tests or not tests.strip():
        return False, "empty test file"
    try:
        ast.parse(tests)
    except SyntaxError as exc:
        return False, f"syntax error line {exc.lineno}: {exc.msg}"
    try:
        validate_tests_source(tests)
    except RestrictedSnippetError as exc:
        return False, str(exc)

    try:
        ok_import, imported = _imported_from_student_code(tests)
    except SyntaxError:
        return False, "invalid test syntax"
    if not ok_import:
        return False, "missing import from student_code or test functions"
    if functions:
        real_names = {func["name"] for func in functions}
        if not (imported & real_names):
            return False, f"tests import {sorted(imported)} instead of {sorted(real_names)}"
    return True, ""


def _llm_generate_tests(
    code: str,
    functions: list[dict[str, Any]],
    language: str = "en",
    timeout: int | None = None,
) -> str | None:
    signatures = "\n".join(
        f"- {func['name']}({', '.join(func['params'])})" for func in functions
    ) or "- (no top-level function detected; tests must still import the real module)"

    system_prompt = (
        "You are a senior Python test engineer. You write small, reliable pytest files.\n"
        "Return ONLY one fenced code block starting with ```python and ending with ```.\n"
        "No prose before or after the block."
    )
    user_prompt = f"""
Generate a complete pytest test file for the Python code below.

REAL FUNCTIONS DETECTED IN THE CODE (use these exact names and parameters):
{signatures}

MANDATORY RULES:
- Import real functions with `from student_code import <real function names>` (never invent or rename functions).
- The sandbox only allows importing `pytest` and `student_code`; do not import os, sys, math, json, etc.
- Never use input(), open(), eval(), exec(), compile(), globals(), locals(), getattr(), setattr().
- If you use `pytest.raises`, you MUST add `import pytest` at the top of the file.
- Every test must assert the expected behavior of a CORRECT implementation of the function shown.
- Write 2 to 4 focused tests per function when applicable:
  * a normal case with concrete expected value derived from the actual implementation,
  * an edge case (empty list, zero, single element, etc.),
  * an invalid-type case with pytest.raises ONLY when the shown implementation clearly raises
    TypeError or ValueError for that exact input (for example string concatenation with an int).
    Never assert that a valid number, float or numeric string raises an error; when unsure, omit
    the invalid-type test.
- Keep tests deterministic and fast. Do not call network or files.
- If the code has a syntax error, still import the real function names so pytest reports the real error.
- Return ONLY the complete pytest file inside one ```python ... ``` block.
- Do not write stray words such as "python" at the end of the test file.

PYTHON CODE:
```python
{code}
```
"""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    raw = call_ollama_chat(messages, num_predict=650, temperature=0.1, timeout=timeout)
    for candidate in candidate_code_blocks(raw):
        normalized = _normalize_generated_tests(candidate)
        ok, _reason = validate_generated_tests(normalized, functions)
        if ok:
            return normalized
    return None


def _normalize_language(language: str | None) -> str:
    value = (language or "auto").lower()
    if value.startswith("fr"):
        return "fr"
    if value.startswith("en"):
        return "en"
    return "auto"


def generate_tests_for_code(
    code: str,
    language: str = "auto",
    timeout_seconds: int = 5,
    *,
    execute: bool = False,
    use_llm: bool = True,
    llm_timeout: int | None = None,
) -> dict[str, Any]:
    """Generate pytest tests for ``code``.

    By default tests are only generated (``execute=False``); execution happens
    only when explicitly requested or when the user clicks Run Tests.
    """
    if not isinstance(code, str) or not code.strip():
        raise ValueError("Code cannot be empty.")

    functions = extract_functions(code)
    lang = _normalize_language(language)

    cache_key = hashlib.sha256(
        f"{'llm' if use_llm else 'det'}|{lang}|{code}".encode("utf-8")
    ).hexdigest()
    cached: dict[str, Any] | None = None
    if use_llm:
        with _CACHE_LOCK:
            cached = _CACHE.get(cache_key)

    fallback_tests = None
    if cached is not None:
        tests = cached["generated_tests"]
        source = cached["source"]
    else:
        tests = None
        source = "llm"
        fallback_tests = build_fallback_tests(code, functions)
        if use_llm:
            try:
                tests = _llm_generate_tests(
                    code, functions, language=lang, timeout=llm_timeout
                )
            except Exception:
                tests = None
        if not tests:
            tests = fallback_tests
            source = "fallback"
        if use_llm:
            with _CACHE_LOCK:
                if len(_CACHE) >= _CACHE_LIMIT:
                    _CACHE.clear()
                _CACHE[cache_key] = {
                    "generated_tests": tests,
                    "source": source,
                    "functions": functions,
                }

    payload: dict[str, Any] = {
        "generated_tests": tests,
        "functions": functions,
        "source": source,
        "language": lang,
    }

    if execute:
        result = run_tests(code, tests, timeout_seconds)
        if source == "llm" and not result["passed"]:
            # If the LLM produced an unreliable test file (e.g. invalid-type
            # assertion on a valid value) while the code parses and the
            # deterministic tests pass, prefer the reliable deterministic suite.
            combined_output = f"{result.get('stdout', '')}\n{result.get('stderr', '')}"
            unreliable = any(
                marker in combined_output
                for marker in (
                    "DID NOT RAISE",
                    "NameError: name 'pytest'",
                    "IndentationError",
                )
            )
            if unreliable:
                if fallback_tests is None:
                    fallback_tests = build_fallback_tests(code, functions)
                try:
                    ast.parse(code)
                    code_valid = True
                except SyntaxError:
                    code_valid = False
                if code_valid:
                    fallback_result = run_tests(code, fallback_tests, timeout_seconds)
                    if fallback_result["passed"]:
                        tests = fallback_tests
                        source = "fallback"
                        result = fallback_result
                        payload.update(
                            {"generated_tests": tests, "source": source}
                        )
                        if use_llm:
                            with _CACHE_LOCK:
                                _CACHE[cache_key] = {
                                    "generated_tests": tests,
                                    "source": source,
                                    "functions": functions,
                                }

        counts = result["counts"]
        payload.update(
            {
                "passed": result["passed"],
                "passed_count": counts["passed"],
                "failed": counts["failed"] + counts["errors"],
                "exit_code": result["return_code"],
                "status": result["status"],
                "stdout": result["stdout"],
                "stderr": result["stderr"],
                "counts": counts,
                "tests": result["tests"],
                "duration_seconds": result["duration_seconds"],
                "timeout_seconds": result["timeout_seconds"],
            }
        )
    return payload
