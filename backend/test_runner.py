"""Run small, user-requested pytest snippets in a time-limited child process."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path


FORBIDDEN_NAMES = {
    "__import__", "eval", "exec", "compile", "open", "input", "globals",
    "locals", "vars", "getattr", "setattr", "delattr", "breakpoint", "__builtins__",
}

_TEST_LINE_RE = re.compile(
    r"^(test_student\.py::[^\s]+)\s+(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b",
    re.MULTILINE,
)
_SUMMARY_COUNT_RE = {
    "passed": re.compile(r"(\d+)\s+passed\b"),
    "failed": re.compile(r"(\d+)\s+failed\b"),
    "errors": re.compile(r"(\d+)\s+errors?\b"),
    "skipped": re.compile(r"(\d+)\s+skipped\b"),
}


class RestrictedSnippetError(ValueError):
    """Raised when a test request exceeds the deliberately small code subset."""


def _validate_source(
    source: str, *, is_test: bool, allow_syntax_error: bool = False
) -> None:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        if allow_syntax_error and not is_test:
            # A student script with a SyntaxError is safe to hand over to pytest:
            # Python raises SyntaxError at import before executing any statement,
            # so pytest can report the real compiler error on the real function.
            return
        raise RestrictedSnippetError(f"Syntaxe invalide à la ligne {exc.lineno}: {exc.msg}") from exc

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            allowed = is_test and (
                isinstance(node, ast.Import) and all(alias.name == "pytest" for alias in node.names)
                or isinstance(node, ast.ImportFrom) and node.module == "student_code"
            )
            if not allowed:
                raise RestrictedSnippetError("Les imports sont interdits dans le code fourni (sauf pytest et student_code dans les tests).")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise RestrictedSnippetError(f"L'appel ou l'accès à {node.id!r} est interdit.")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise RestrictedSnippetError("Les attributs spéciaux Python (__...) sont interdits.")


def validate_tests_source(tests: str) -> None:
    """Validate generated/supplied pytest source against sandbox restrictions."""
    _validate_source(tests, is_test=True)


def _parse_pytest_output(stdout: str, stderr: str) -> tuple[dict[str, int], list[dict[str, str]]]:
    """Extract per-test outcomes and summary counters from real pytest output."""
    combined = f"{stdout}\n{stderr}"
    tests = [
        {"name": match.group(1).split("::", 1)[-1], "node_id": match.group(1), "status": match.group(2)}
        for match in _TEST_LINE_RE.finditer(combined)
    ]

    # The final summary line is the most reliable source for counters.
    summary_line = ""
    for line in reversed(combined.splitlines()):
        if any(pattern.search(line) for pattern in _SUMMARY_COUNT_RE.values()):
            summary_line = line
            break

    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
    for key, pattern in _SUMMARY_COUNT_RE.items():
        match = pattern.search(summary_line)
        if match:
            counts[key] = int(match.group(1))

    # If pytest aborted before printing a summary, fall back to parsed test lines.
    if not summary_line and tests:
        for test in tests:
            status = test["status"].lower()
            if status == "passed":
                counts["passed"] += 1
            elif status in {"failed", "xfail"}:
                counts["failed"] += 1
            elif status in {"error", "xpass"}:
                counts["errors"] += 1
            elif status == "skipped":
                counts["skipped"] += 1

    counts["total"] = counts["passed"] + counts["failed"] + counts["errors"] + counts["skipped"]
    return counts, tests


def run_tests(code: str, tests: str, timeout_seconds: int = 5) -> dict:
    """Execute a constrained pytest snippet and return real process evidence."""
    # Student code may contain a SyntaxError: let pytest import it and show the
    # real compiler error instead of rejecting the request with HTTP 422.
    _validate_source(code, is_test=False, allow_syntax_error=True)
    _validate_source(tests, is_test=True)

    started_at = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="mentor-tests-") as directory:
        workdir = Path(directory)
        (workdir / "student_code.py").write_text(code, encoding="utf-8")
        (workdir / "test_student.py").write_text(tests, encoding="utf-8")
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONIOENCODING": "utf-8",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "TMP": str(workdir),
            "TEMP": str(workdir),
            "TMPDIR": str(workdir),
        }
        if os.name == "nt":
            environment["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
        try:
            result = subprocess.run(
                [
                    sys.executable, "-I", "-m", "pytest",
                    "-v", "--tb=short", "--no-header", "-p", "no:cacheprovider",
                    "test_student.py",
                ],
                cwd=workdir,
                env=environment,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            def as_text(value: str | bytes | None) -> str:
                if value is None:
                    return ""
                return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else value

            return {
                "status": "timeout",
                "passed": False,
                "return_code": None,
                "exit_code": None,
                "stdout": as_text(exc.stdout)[-8_000:],
                "stderr": as_text(exc.stderr)[-8_000:],
                "timeout_seconds": timeout_seconds,
                "duration_seconds": round(time.perf_counter() - started_at, 3),
                "generated_tests": tests,
                "passed_count": 0,
                "failed": 0,
                "counts": {"passed": 0, "failed": 0, "errors": 0, "skipped": 0, "total": 0},
                "tests": [],
            }

    stdout = result.stdout[-8_000:]
    stderr = result.stderr[-8_000:]
    counts, parsed_tests = _parse_pytest_output(stdout, stderr)
    passed = result.returncode == 0 and counts["failed"] == 0 and counts["errors"] == 0
    return {
        "status": "passed" if passed else "failed",
        "passed": passed,
        "return_code": result.returncode,
        "exit_code": result.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "timeout_seconds": timeout_seconds,
        "duration_seconds": round(time.perf_counter() - started_at, 3),
        "generated_tests": tests,
        "passed_count": counts["passed"],
        "failed": counts["failed"] + counts["errors"],
        "counts": counts,
        "tests": parsed_tests,
    }
