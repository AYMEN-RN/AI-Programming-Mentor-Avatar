from backend.services import ast_hint_lines, ast_hints, detect_code
from backend.test_runner import run_tests
from rag_module.generation.spoken import (
    build_spoken_fields,
    detect_language,
    sanitize_spoken_text,
)


def test_run_tests_reports_counts_and_per_test_status():
    result = run_tests(
        "def add(a, b):\n    return a + b\n",
        "from student_code import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
        10,
    )
    assert result["status"] == "passed"
    assert result["counts"] == {"passed": 1, "failed": 0, "errors": 0, "skipped": 0, "total": 1}
    assert result["tests"] == [
        {"name": "test_add", "node_id": "test_student.py::test_add", "status": "PASSED"}
    ]


def test_run_tests_reports_failure_truthfully():
    result = run_tests(
        "def add(a, b):\n    return a - b\n",
        "from student_code import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
        10,
    )
    assert result["status"] == "failed"
    assert result["passed"] is False
    assert result["counts"]["failed"] == 1
    assert result["counts"]["passed"] == 0
    assert result["tests"][0]["status"] == "FAILED"


def test_spoken_text_has_no_markdown_citations_or_code_punctuation():
    raw = """### Problem
The code uses `arr[len(arr)]` which is **out of range** [Source 1].

### Sources
- [Source 1] Built-in Exceptions

SPOKEN:
**Problem** The code fails with an IndexError because it accesses a list index that does not exist [Source 1]. Use the last valid index instead of writing numbers[5] := {ok}.
"""
    explanation, spoken, lang = build_spoken_fields(
        raw, "en", {"predicted_label": "index_key_error"}
    )
    assert "### Problem" in explanation
    assert "SPOKEN:" not in explanation
    assert lang == "en"
    assert 2 <= len(spoken.split(".")) <= 6
    assert spoken
    for forbidden in ["**", "`", "[Source", "(", ")", "{", "}", ":=", "#", "numbers[5]"]:
        assert forbidden not in spoken


def test_spoken_text_is_generated_even_without_marker_in_french():
    raw = """### Problème
La fonction accède à un indice hors limites.

### Explication
La liste contient trois éléments, donc l'indice cinq provoque une erreur.

### Correction
Utilise le dernier indice valide.

### Pourquoi ça fonctionne
C'est le plus grand indice autorisé.
"""
    explanation, spoken, lang = build_spoken_fields(
        raw, "fr", {"predicted_label": "index_key_error"}
    )
    assert explanation
    assert lang == "fr"
    assert spoken
    assert "###" not in spoken and "`" not in spoken
    assert detect_language(spoken) == "fr"


def test_ast_hints_detect_common_python_defects():
    logic = "def total_sum(nums):\n    total = 0\n    for n in nums:\n        total + n\n    return total\n"
    hints = ast_hints(logic)
    assert any("discards its result" in hint for hint in hints)
    assert ast_hint_lines(hints) == [4]

    index = "numbers = [10, 20, 30]\nprint(numbers[5])\n"
    hints = ast_hints(index)
    assert any("out of range" in hint and "length 3" in hint for hint in hints)

    string_concat = 'def label(age):\n    return "Age: " + age\n'
    hints = ast_hints(string_concat)
    assert any("string and a non-string" in hint for hint in hints)


class _CleanDetectorStub:
    """Stub ML detector that predicts clean while the AST check finds a defect."""

    model_name = "stub-clean"

    def predict(self, code, explain_lines=True, top_k=3):
        labels = ["clean", "syntax_error", "name_error", "type_error", "index_key_error", "logic_bug"]
        return {
            "has_defect": False,
            "predicted_label": "clean",
            "confidence": 0.6,
            "top_predictions": [{"label": "clean", "score": 0.6}] + [
                {"label": label, "score": 0.08} for label in labels[1:top_k]
            ],
            "probabilities": {label: (0.6 if label == "clean" else 0.08) for label in labels},
            "suspected_lines": [],
            "truncated": False,
            "model_name": self.model_name,
            "device": "cpu",
        }


def test_ast_override_marks_obvious_index_error_when_model_says_clean():
    code = "numbers = [10, 20, 30]\nprint(numbers[5])\n"
    result = detect_code(code, _CleanDetectorStub(), True, 3)
    assert result["has_defect"] is True
    assert result["predicted_label"] == "index_key_error"
    assert result["ast_override"] is True
    assert result["suspected_lines"] == [2]
    assert result["top_predictions"][0]["label"] == "index_key_error"


def test_sanitize_spoken_text_strips_fences_and_symbols():
    clean = sanitize_spoken_text(
        "```python\nx = len(arr)\n```\nChange `arr[len(arr)]` to arr[-1].",
        "en",
    )
    assert "```" not in clean
    assert "(" not in clean and ")" not in clean and "[" not in clean
    assert "length of arr" in clean
    assert "Change arr the length of arr to arr -1." == clean
