"""Adapters around the student 1 detector and student 2 RAG modules."""

from __future__ import annotations

import ast
import importlib
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ML_ROOT = ROOT / "ml_defect_detector"
RAG_ROOT = ROOT / "rag_module"


def static_analysis(code: str) -> dict[str, Any]:
    """Parse code and return compiler diagnostics with 1-based locations."""
    try:
        ast.parse(code)
        compile(code, "<submitted_code>", "exec")
    except (SyntaxError, IndentationError, TabError) as exc:
        return {
            "valid_syntax": False,
            "diagnostics": [{
                "kind": type(exc).__name__,
                "message": exc.msg,
                "line": exc.lineno,
                "column": exc.offset,
                "source_line": exc.text.rstrip("\n") if exc.text else None,
            }],
        }
    return {"valid_syntax": True, "diagnostics": []}


def ast_hints(code: str) -> list[str]:
    """Return deterministic AST hints for common student mistakes."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    hints: list[str] = []
    seen: set[str] = set()

    def add_hint(text: str) -> None:
        if text not in seen:
            seen.add(text)
            hints.append(text)

    # Collect simple literal sequences assigned to names (for bounds checking).
    literal_sequences: dict[str, list[tuple[int, int]]] = {}
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            value = node.value
            length: int | None = None
            if isinstance(value, (ast.List, ast.Tuple)):
                length = len(value.elts)
            elif isinstance(value, ast.Constant) and isinstance(value.value, (str, bytes)):
                length = len(value.value)
            if length is not None:
                literal_sequences.setdefault(node.targets[0].id, []).append((node.lineno, length))

    for node in ast.walk(tree):
        # 1. Bare binary/comparison expression statement whose result is discarded.
        if isinstance(node, ast.Expr):
            value = node.value
            if isinstance(value, ast.BinOp) and not isinstance(value.op, ast.Mod):
                expr = ast.unparse(value)
                add_hint(
                    f"Line {node.lineno}: bare expression '{expr}' discards its result; "
                    "an assignment or augmented assignment may be missing."
                )
            elif isinstance(value, ast.Compare):
                add_hint(
                    f"Line {node.lineno}: comparison result is evaluated and discarded; "
                    "the intended behavior may be incomplete."
                )

        # 2. String concatenation with a non-string operand -> TypeError.
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = node.left, node.right

            def is_string_like(operand: ast.AST) -> bool:
                if isinstance(operand, ast.Constant) and isinstance(operand.value, str):
                    return True
                if isinstance(operand, ast.JoinedStr):
                    return True
                if (
                    isinstance(operand, ast.Call)
                    and isinstance(operand.func, ast.Name)
                    and operand.func.id == "str"
                ):
                    return True
                return False

            if is_string_like(left) != is_string_like(right):
                expr = ast.unparse(node)
                add_hint(
                    f"Line {node.lineno}: '{expr}' adds a string and a non-string value; "
                    "convert the non-string value with str(...)."
                )

        # 3. Off-by-one subscript seq[len(seq)] -> IndexError.
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name)
            and isinstance(node.slice, ast.Call)
            and isinstance(node.slice.func, ast.Name)
            and node.slice.func.id == "len"
            and len(node.slice.args) == 1
            and isinstance(node.slice.args[0], ast.Name)
            and node.slice.args[0].id == node.value.id
        ):
            expr = ast.unparse(node)
            add_hint(
                f"Line {node.lineno}: '{expr}' is always out of range; "
                "the last valid index is len(...) - 1."
            )

        # 4. Constant index on a literal list/string variable that is out of bounds.
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name)
            and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, int)
            and not isinstance(node.slice.value, bool)
        ):
            name = node.value.id
            assignments = literal_sequences.get(name, [])
            preceding = [(line, length) for line, length in assignments if line < node.lineno]
            if preceding:
                _, length = max(preceding, key=lambda item: item[0])
                index = node.slice.value
                if length == 0 or index >= length or index < -length:
                    add_hint(
                        f"Line {node.lineno}: index {index} is out of range for '{name}' "
                        f"of length {length}; valid indices are 0 to {max(length - 1, 0)}."
                    )

        # 5. Numeric values accidentally stored as strings in dicts (e.g. "quantity": "2").
        if isinstance(node, ast.Dict):
            numeric_keys = {
                "quantity", "qty", "price", "amount", "count", "age", "total",
                "tax", "discount", "rate", "weight", "stock",
            }
            for key_node, value_node in zip(node.keys, node.values):
                if (
                    isinstance(key_node, ast.Constant)
                    and isinstance(key_node.value, str)
                    and key_node.value.lower() in numeric_keys
                    and isinstance(value_node, ast.Constant)
                    and isinstance(value_node.value, str)
                    and re.fullmatch(r"-?\d+(?:\.\d+)?", value_node.value.strip())
                ):
                    add_hint(
                        f"Line {value_node.lineno}: value for '{key_node.value}' is the "
                        f"string '{value_node.value}'; it looks numeric and can cause a "
                        "TypeError in arithmetic, use a number instead."
                    )

    return hints


def ast_hint_lines(hints: list[str]) -> list[int]:
    """Extract 1-based line numbers referenced by AST hints."""
    lines: set[int] = set()
    for hint in hints:
        match = re.match(r"Line (\d+):", hint)
        if match:
            lines.add(int(match.group(1)))
    return sorted(lines)


def load_detector() -> Any | None:
    """Load CodeBERT when present, or fall back to the trained TF-IDF baseline."""
    if str(ML_ROOT) not in sys.path:
        sys.path.insert(0, str(ML_ROOT))

    model_dir = Path(os.getenv("MENTOR_MODEL_DIR", ML_ROOT / "models" / "codebert_python"))
    has_codebert_weights = (
        model_dir.is_dir()
        and (model_dir / "config.json").is_file()
        and (
            (model_dir / "model.safetensors").is_file()
            or (model_dir / "pytorch_model.bin").is_file()
        )
    )
    module = importlib.import_module("src.detector")
    if has_codebert_weights:
        return module.CodeDefectDetector(model_dir=str(model_dir))

    baseline_path = ML_ROOT / "models" / "baseline" / "tfidf_logreg.joblib"
    if not baseline_path.is_file():
        train_csv = ML_ROOT / "data" / "processed" / "train.csv"
        if train_csv.is_file():
            train_baseline = importlib.import_module("src.train_baseline")
            train_baseline.main()

    if baseline_path.is_file():
        return module.BaselineDefectDetector(model_path=str(baseline_path))

    return None


def detect_code(code: str, detector: Any | None, explain_lines: bool, top_k: int) -> dict[str, Any]:
    """Prefer CodeBERT when available, while always returning parser feedback."""
    syntax = static_analysis(code)
    hints = ast_hints(code) if syntax["valid_syntax"] else []
    hint_lines = ast_hint_lines(hints)
    if not syntax["valid_syntax"]:
        return {
            "has_defect": True,
            "predicted_label": "syntax_error",
            "confidence": 1.0,
            "top_predictions": [{"label": "syntax_error", "score": 1.0}],
            "probabilities": {"syntax_error": 1.0},
            "suspected_lines": [syntax["diagnostics"][0]["line"]] if syntax["diagnostics"][0]["line"] else [],
            "truncated": False,
            "model_name": "python-ast",
            "device": "cpu",
            "static_analysis": syntax,
            "ast_hints": hints,
            "ast_hint_lines": hint_lines,
        }
    if detector is None:
        return {
            "static_analysis": syntax,
            "model_available": False,
            "ast_hints": hints,
            "ast_hint_lines": hint_lines,
        }
    result = detector.predict(code, explain_lines=explain_lines, top_k=top_k)
    result["static_analysis"] = syntax
    result["model_available"] = True
    result["ast_hints"] = hints
    result["ast_hint_lines"] = hint_lines

    # Deterministic AST hints can catch obvious defects the ML model misses.
    if hints and not result.get("has_defect"):
        override_label = None
        for hint in hints:
            lowered = hint.lower()
            if "out of range" in lowered:
                override_label = "index_key_error"
                break
            if "string and a non-string" in lowered:
                override_label = "type_error"
                break
            if "discards its result" in lowered or "comparison result" in lowered:
                override_label = "logic_bug"
                break
        if override_label:
            probabilities = dict(result.get("probabilities") or {})
            if probabilities:
                probabilities[override_label] = max(
                    float(probabilities.get(override_label, 0.0)), 0.9
                )
                total = sum(float(value) for value in probabilities.values()) or 1.0
                probabilities = {
                    name: float(value) / total for name, value in probabilities.items()
                }
                ordered = sorted(
                    probabilities.items(), key=lambda item: item[1], reverse=True
                )[: max(1, min(int(top_k), len(probabilities)))]
                result["probabilities"] = probabilities
                result["top_predictions"] = [
                    {"label": name, "score": float(score)} for name, score in ordered
                ]
                result["confidence"] = round(float(probabilities[override_label]), 4)
            else:
                result["confidence"] = 0.9
            result["has_defect"] = True
            result["predicted_label"] = override_label
            result["ast_override"] = True
            suspected = list(result.get("suspected_lines") or [])
            for line_number in hint_lines:
                if line_number not in suspected:
                    suspected.append(line_number)
            result["suspected_lines"] = sorted(suspected)

    return result


def mentor_answer(
    code: str,
    detection: dict[str, Any],
    question: str | None,
    top_k: int,
    language: str = "auto",
) -> dict[str, Any]:
    """Call the existing hybrid retriever and Ollama generator on demand."""
    if str(RAG_ROOT) not in sys.path:
        sys.path.insert(0, str(RAG_ROOT))
    retriever = importlib.import_module("retrieval.hybrid_retriever")
    generator = importlib.import_module("generation.llm_generator")
    context = retriever.retrieve_for_detection(
        code=code,
        detection=detection,
        question=question,
        top_k=top_k,
    )
    return generator.generate_answer(
        code, detection, context, question=question, language=language
    )
