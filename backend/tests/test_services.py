from backend.services import detect_code, static_analysis
from backend.test_runner import RestrictedSnippetError, run_tests


def test_static_analysis_reports_syntax_error_line():
    result = static_analysis("def add(a, b\n    return a + b\n")
    assert result["valid_syntax"] is False
    assert result["diagnostics"][0]["kind"] == "SyntaxError"
    assert result["diagnostics"][0]["line"] == 1


def test_static_analysis_accepts_valid_python():
    assert static_analysis("def add(a, b):\n    return a + b\n") == {
        "valid_syntax": True,
        "diagnostics": [],
    }


def test_syntax_error_detection_does_not_need_codebert():
    result = detect_code("def add(a, b\n    return a + b", None, True, 3)
    assert result["predicted_label"] == "syntax_error"
    assert result["suspected_lines"] == [1]


def test_run_tests_returns_real_pytest_result():
    result = run_tests("def add(a, b):\n    return a + b\n", "from student_code import add\n\ndef test_add():\n    assert add(2, 3) == 5\n")
    assert result["status"] == "passed"
    assert "1 passed" in result["stdout"]


def test_runner_rejects_imports_from_submitted_code():
    try:
        run_tests("import os\n", "def test_placeholder():\n    assert True\n")
    except RestrictedSnippetError as exc:
        assert "imports" in str(exc)
    else:
        raise AssertionError("Unsafe import should be rejected")
