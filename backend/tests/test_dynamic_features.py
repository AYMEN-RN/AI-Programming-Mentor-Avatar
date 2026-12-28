import ast

from fastapi.testclient import TestClient

import backend.fixer as fixer_module
import backend.test_generator as generator_module
from backend.fixer import auto_repair_syntax, generate_fixed_code
from backend.main import app
from backend.test_generator import (
    build_fallback_tests,
    extract_functions,
    generate_tests_for_code,
)

CUSTOM_BUGGY = '''def calculate_cart_total(shopping_cart):
    total = 0.0
    for item in shopping_cart:
        price = item["price"]
        quantity = item["quantity"]
        total += price * quantity
    return total


cart = [
    {"name": "Book", "price": 12.5, "quantity": "2"},
    {"name": "Pen", "price": 2.0, "quantity": "3"},
]


print(calculate_cart_total(cart)
'''


def test_extract_functions_real_names_with_ast_and_syntax_error_regex():
    valid = "def calculate_cart_total(shopping_cart, tax=0):\n    return 0\n"
    functions = extract_functions(valid)
    assert functions[0]["name"] == "calculate_cart_total"
    assert functions[0]["params"] == ["shopping_cart", "tax"]

    functions_buggy = extract_functions(CUSTOM_BUGGY)
    assert functions_buggy[0]["name"] == "calculate_cart_total"
    assert functions_buggy[0]["params"] == ["shopping_cart"]


def test_fallback_tests_use_current_code_function_and_never_hardcoded_name():
    functions = extract_functions(CUSTOM_BUGGY)
    tests = build_fallback_tests(CUSTOM_BUGGY, functions)
    assert "from student_code import calculate_cart_total" in tests
    assert "calculate_sum" not in tests
    ast.parse(tests)


def test_dynamic_generation_reports_real_syntax_error_then_passes_after_fix():
    # Default generation must NOT execute tests.
    generated_only = generate_tests_for_code(CUSTOM_BUGGY, "fr", use_llm=False)
    assert "generated_tests" in generated_only
    assert "calculate_cart_total" in generated_only["generated_tests"]
    assert "calculate_sum" not in generated_only["generated_tests"]
    assert "passed" not in generated_only
    assert "stdout" not in generated_only
    assert "exit_code" not in generated_only

    # Explicit execution returns real pytest evidence.
    generated = generate_tests_for_code(
        CUSTOM_BUGGY, "fr", use_llm=False, execute=True
    )
    assert generated["passed"] is False
    assert generated["exit_code"] not in (0, None)
    assert generated["status"] == "failed"
    assert generated["failed"] >= 1
    assert "calculate_cart_total" in generated["generated_tests"]
    assert "calculate_sum" not in generated["generated_tests"]
    combined = generated["stdout"] + generated["stderr"]
    assert "SyntaxError" in combined
    assert "student_code" in combined

    fixed = generate_fixed_code(CUSTOM_BUGGY, generated, use_llm=False)
    assert fixed["valid_syntax"] is True
    assert fixed["changed"] is True
    assert fixed["corrected_code"] == fixed["fixed_code"]
    assert '"quantity": 2' in fixed["corrected_code"]
    ast.parse(fixed["corrected_code"])

    generated_after = generate_tests_for_code(
        fixed["corrected_code"], "fr", use_llm=False, execute=True
    )
    assert generated_after["passed"] is True
    assert generated_after["exit_code"] == 0
    assert generated_after["counts"]["passed"] >= 1
    assert generated_after["counts"]["failed"] == 0
    assert "calculate_cart_total" in generated_after["generated_tests"]


def test_auto_repair_syntax_adds_missing_parenthesis_and_colon():
    code = CUSTOM_BUGGY
    repaired, changed = auto_repair_syntax(code)
    assert changed is True
    ast.parse(repaired)
    assert repaired.rstrip().endswith("print(calculate_cart_total(cart))")

    colon_code = "def greet(name)\n    return name\n"
    repaired_colon, changed_colon = auto_repair_syntax(colon_code)
    assert changed_colon is True
    ast.parse(repaired_colon)


def test_fixer_extracts_code_block_surrounded_by_prose(monkeypatch):
    fenced_response = (
        "Sure! Here is the corrected code:\n\n```python\n"
        "def calculate_cart_total(shopping_cart):\n"
        "    total = 0.0\n"
        "    for item in shopping_cart:\n"
        "        total += item[\"price\"] * item[\"quantity\"]\n"
        "    return total\n"
        "```\n\nThis should work now."
    )

    def fake_llm_fix(code, detection_result, question, language, timeout):
        candidate = fixer_module._extract_code_candidate(fenced_response)
        repaired, _ = fixer_module.auto_repair_syntax(candidate)
        assert "def calculate_cart_total" in repaired
        assert "Sure!" not in repaired
        assert "This should work" not in repaired
        return repaired, "llm", []

    monkeypatch.setattr(fixer_module, "_llm_fix", fake_llm_fix)
    result = generate_fixed_code(
        'def calculate_cart_total(shopping_cart):\n    return "Age: " + age\n',
        {"predicted_label": "type_error"},
        use_llm=True,
    )
    assert result["valid_syntax"] is True
    assert result["corrected_code"].startswith("def calculate_cart_total")


def test_generate_tests_endpoint_and_fix_endpoint_fallback(monkeypatch):
    # Avoid calling the real LLM from unit tests.
    monkeypatch.setattr(generator_module, "_llm_generate_tests", lambda *a, **k: None)
    monkeypatch.setattr(
        fixer_module,
        "_llm_fix",
        lambda code, detection, question, language, timeout: (None, "deterministic", []),
    )

    client = TestClient(app)
    code = CUSTOM_BUGGY.replace("calculate_cart_total", "compute_invoice_total")

    # Default /tests/generate must only generate tests, never execute them.
    response = client.post(
        "/tests/generate",
        json={"code": code, "language": "fr", "timeout_seconds": 5},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert "generated_tests" in data
    assert "compute_invoice_total" in data["generated_tests"]
    assert "calculate_sum" not in data["generated_tests"]
    assert "passed" not in data
    assert "stdout" not in data
    assert "exit_code" not in data

    # Execution happens only when explicitly requested.
    executed_response = client.post(
        "/tests/generate",
        json={"code": code, "language": "fr", "timeout_seconds": 5, "execute": True},
    )
    assert executed_response.status_code == 200, executed_response.text
    executed = executed_response.json()
    for field in ("passed", "failed", "exit_code", "stdout", "stderr", "counts", "tests"):
        assert field in executed
    assert executed["passed"] is False
    assert executed["exit_code"] not in (0, None)
    assert "SyntaxError" in (executed["stdout"] + executed["stderr"])

    fix_response = client.post(
        "/fix",
        json={
            "code": code,
            "detection_result": {"predicted_label": "syntax_error"},
            "language": "fr",
        },
    )
    assert fix_response.status_code == 200, fix_response.text
    fix_data = fix_response.json()
    assert "corrected_code" in fix_data
    assert fix_data["valid_syntax"] is True
    assert fix_data["changed"] is True
    assert '"quantity": 2' in fix_data["corrected_code"]
    ast.parse(fix_data["corrected_code"])
