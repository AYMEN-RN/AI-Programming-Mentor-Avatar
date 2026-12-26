"""Run small, user-requested pytest snippets in a time-limited child process."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
from pathlib import Path


FORBIDDEN_NAMES = {
    "__import__", "eval", "exec", "compile", "open", "input", "globals",
    "locals", "vars", "getattr", "setattr", "delattr", "breakpoint", "__builtins__",
}


class RestrictedSnippetError(ValueError):
    """Raised when a test request exceeds the deliberately small code subset."""


def _validate_source(source: str, *, is_test: bool) -> None:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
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


def run_tests(code: str, tests: str, timeout_seconds: int = 5) -> dict:
    """Execute a constrained pytest snippet and return process evidence."""
    _validate_source(code, is_test=False)
    _validate_source(tests, is_test=True)
    with tempfile.TemporaryDirectory(prefix="mentor-tests-") as directory:
        workdir = Path(directory)
        (workdir / "student_code.py").write_text(code, encoding="utf-8")
        (workdir / "test_student.py").write_text(tests, encoding="utf-8")
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONIOENCODING": "utf-8",
            "TMP": str(workdir),
            "TEMP": str(workdir),
            "TMPDIR": str(workdir),
        }
        if os.name == "nt":
            environment["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-m", "pytest", "-q", "test_student.py"],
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
                "stdout": as_text(exc.stdout)[-8_000:],
                "stderr": as_text(exc.stderr)[-8_000:],
                "timeout_seconds": timeout_seconds,
            }
    return {
        "status": "passed" if result.returncode == 0 else "failed",
        "passed": result.returncode == 0,
        "return_code": result.returncode,
        "stdout": result.stdout[-8_000:],
        "stderr": result.stderr[-8_000:],
        "timeout_seconds": timeout_seconds,
    }
