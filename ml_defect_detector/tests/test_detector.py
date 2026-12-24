import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from detector import CodeDefectDetector, LABELS  # noqa: E402

VALID_LABELS = set(LABELS.values())
REQUIRED_KEYS = {
    "has_defect",
    "predicted_label",
    "confidence",
    "top_predictions",
    "probabilities",
    "suspected_lines",
    "truncated",
    "model_name",
    "device",
}

SYNTAX_ERROR_CODE = "def add(a, b:\n    return a + b\n"
TYPE_ERROR_CODE = 'def label(x):\n    return "Result: " + x\n'
INDEX_KEY_ERROR_CODE = "def get_last(arr):\n    return arr[len(arr)]\n"
NAME_ERROR_CODE = "def square(x):\n    result = x * x\n    return reslt\n"
CLEAN_CODE = "def add(a, b):\n    return a + b\n"


@pytest.fixture(scope="module")
def detector():
    model_dir = str(ROOT / "models" / "codebert_python")
    return CodeDefectDetector(model_dir=model_dir)


def test_model_loads(detector):
    assert detector.model_name == "microsoft/codebert-base"
    assert detector.model is not None
    assert detector.tokenizer is not None
    assert not detector.model.training
    assert str(detector.device) in {"cuda", "cpu"}
    if detector.device.type == "cuda":
        assert any(p.is_cuda for p in detector.model.parameters())


def test_output_schema_complete(detector):
    result = detector.predict(SYNTAX_ERROR_CODE)

    assert set(result.keys()) == REQUIRED_KEYS
    assert isinstance(result["has_defect"], bool)
    assert result["predicted_label"] in VALID_LABELS
    assert isinstance(result["confidence"], float)
    assert 0.0 <= result["confidence"] <= 1.0

    probs = result["probabilities"]
    assert set(probs.keys()) == VALID_LABELS
    assert all(isinstance(v, float) for v in probs.values())
    assert all(0.0 <= v <= 1.0 for v in probs.values())
    assert math.isclose(sum(probs.values()), 1.0, abs_tol=1e-4)

    top = result["top_predictions"]
    assert isinstance(top, list) and len(top) == 3
    assert all(set(item.keys()) == {"label", "score"} for item in top)
    assert all(item["label"] in VALID_LABELS for item in top)
    scores = [item["score"] for item in top]
    assert scores == sorted(scores, reverse=True)
    assert top[0]["label"] == result["predicted_label"]
    assert math.isclose(top[0]["score"], probs[result["predicted_label"]], abs_tol=1e-6)
    assert math.isclose(result["confidence"], round(probs[result["predicted_label"]], 4), abs_tol=1e-6)

    assert isinstance(result["suspected_lines"], list)
    assert isinstance(result["truncated"], bool)
    assert result["model_name"] == "microsoft/codebert-base"
    assert isinstance(result["device"], str)


@pytest.mark.parametrize(
    "expected_label,code",
    [
        ("clean", CLEAN_CODE),
        ("syntax_error", SYNTAX_ERROR_CODE),
        ("type_error", TYPE_ERROR_CODE),
        ("index_key_error", INDEX_KEY_ERROR_CODE),
        ("name_error", NAME_ERROR_CODE),
    ],
)
def test_concrete_python_snippets(detector, expected_label, code):
    result = detector.predict(code)
    assert result["predicted_label"] == expected_label
    assert result["has_defect"] is (expected_label != "clean")
    if expected_label == "clean":
        assert result["suspected_lines"] == []
    else:
        assert len(result["suspected_lines"]) >= 1


@pytest.mark.parametrize(
    "code",
    [SYNTAX_ERROR_CODE, TYPE_ERROR_CODE, INDEX_KEY_ERROR_CODE, NAME_ERROR_CODE],
)
def test_suspected_lines_bounds_for_defects(detector, code):
    result = detector.predict(code, explain_lines=True)
    assert result["has_defect"] is True
    lines = code.splitlines()
    assert 1 <= len(result["suspected_lines"]) <= 2
    assert all(isinstance(n, int) for n in result["suspected_lines"])
    assert all(1 <= n <= len(lines) for n in result["suspected_lines"])
    # Triées par importance décroissante (pas de doublons)
    assert len(set(result["suspected_lines"])) == len(result["suspected_lines"])


def test_suspected_lines_empty_when_explain_disabled(detector):
    result = detector.predict(INDEX_KEY_ERROR_CODE, explain_lines=False)
    assert result["has_defect"] is True
    assert result["suspected_lines"] == []


def test_clean_has_no_suspected_lines(detector):
    result = detector.predict(CLEAN_CODE, explain_lines=True)
    assert result["predicted_label"] == "clean"
    assert result["has_defect"] is False
    assert result["suspected_lines"] == []


def test_empty_and_whitespace_raise_value_error(detector):
    for bad in ["", "   ", "\n\t  \n"]:
        with pytest.raises(ValueError):
            detector.predict(bad)


def test_truncated_flag_and_top_k(detector):
    long_code = "def f():\n" + "    x = 1\n" * 120
    result = detector.predict(long_code, explain_lines=False, top_k=2)
    assert result["truncated"] is True
    assert len(result["top_predictions"]) == 2
    assert result["suspected_lines"] == []
