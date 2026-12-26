"""Outil de test manuel comparant la baseline TF-IDF et CodeBERT.

Usage :
    python src/manual_test.py                # 6 cas de démonstration puis mode interactif si terminal
    python src/manual_test.py --interactive  # force le mode interactif
    python src/manual_test.py --no-interactive
"""

from __future__ import annotations

import argparse
import numbers
import sys
import time
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from detector import CodeDefectDetector, LABELS, LABEL_TO_ID  # noqa: E402

BASELINE_PATH = ROOT / "models" / "baseline" / "tfidf_logreg.joblib"
CODEBERT_DIR = ROOT / "models" / "codebert_python"
LABEL_ORDER = [LABELS[i] for i in sorted(LABELS)]

TEST_CASES = [
    {
        "expected": "clean",
        "title": "Addition de deux nombres",
        "code": "def add(a, b):\n    return a + b\n",
    },
    {
        "expected": "syntax_error",
        "title": "Deux-points manquant dans la signature",
        "code": "def add(a, b:\n    return a + b\n",
    },
    {
        "expected": "name_error",
        "title": "Variable mal orthographiée",
        "code": "def square(x):\n    result = x * x\n    return reslt\n",
    },
    {
        "expected": "type_error",
        "title": "Concaténation str + int",
        "code": 'def label(x):\n    return "Result: " + x\n',
    },
    {
        "expected": "index_key_error",
        "title": "Index hors bornes",
        "code": "def get_last(arr):\n    return arr[len(arr)]\n",
    },
    {
        "expected": "logic_bug",
        "title": "Accumulation incorrecte dans une boucle",
        "code": (
            "def sum_list(numbers):\n"
            "    total = 0\n"
            "    for n in numbers:\n"
            "        total = total + n + 1\n"
            "    return total\n"
        ),
    },
]


def normalize_label(raw_label) -> str:
    """Convertit un label du joblib (int, str numérique ou nom) en nom standard."""
    if isinstance(raw_label, str):
        stripped = raw_label.strip()
        if stripped in LABEL_TO_ID:
            return stripped
        try:
            numeric = int(stripped)
        except ValueError:
            return stripped
        return LABELS.get(numeric, stripped)

    if isinstance(raw_label, numbers.Integral):
        return LABELS.get(int(raw_label), str(raw_label))

    if isinstance(raw_label, numbers.Real) and float(raw_label).is_integer():
        return LABELS.get(int(raw_label), str(raw_label))

    return str(raw_label)


class BaselinePredictor:
    """Adaptateur pour le pipeline joblib TF-IDF + LogisticRegression."""

    def __init__(self, model_path: Path):
        self.pipeline = joblib.load(model_path)
        if hasattr(self.pipeline, "named_steps") and "clf" in self.pipeline.named_steps:
            raw_classes = self.pipeline.named_steps["clf"].classes_
        elif hasattr(self.pipeline, "classes_"):
            raw_classes = self.pipeline.classes_
        else:
            raise ValueError("Impossible de lire classes_ sur le modèle baseline.")

        self.raw_classes = list(raw_classes)
        self.labels = [normalize_label(c) for c in self.raw_classes]

    def predict(self, code: str) -> dict:
        start = time.perf_counter()
        proba = self.pipeline.predict_proba([code])[0]
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        label_probs = {}
        for label, prob in zip(self.labels, proba):
            label_probs[label] = label_probs.get(label, 0.0) + float(prob)

        probabilities = {label: label_probs.get(label, 0.0) for label in LABEL_ORDER}
        predicted_label = max(LABEL_ORDER, key=lambda name: probabilities[name])
        confidence = probabilities[predicted_label]

        return {
            "predicted_label": predicted_label,
            "confidence": confidence,
            "probabilities": probabilities,
            "elapsed_ms": elapsed_ms,
        }


def load_models() -> tuple[BaselinePredictor, CodeDefectDetector]:
    if not BASELINE_PATH.is_file():
        raise FileNotFoundError(
            f"Modèle baseline introuvable : {BASELINE_PATH}. "
            "Lancez d'abord `python src/train_baseline.py`."
        )
    if not CODEBERT_DIR.is_dir():
        raise FileNotFoundError(
            f"Modèle CodeBERT introuvable : {CODEBERT_DIR}. "
            "Lancez d'abord `python src/train_codebert.py`."
        )

    print("Chargement de la baseline (TF-IDF + LogisticRegression)...")
    baseline = BaselinePredictor(BASELINE_PATH)

    print("Chargement de CodeBERT...")
    codebert = CodeDefectDetector(model_dir=str(CODEBERT_DIR))
    print(f"Modèles chargés. CodeBERT tourne sur : {codebert.device}")
    return baseline, codebert


def format_code_block(code: str) -> str:
    lines = code.splitlines() or [""]
    width = len(str(len(lines)))
    return "\n".join(f"  {i:>{width}} | {line}" for i, line in enumerate(lines, start=1))


def run_test_cases(baseline: BaselinePredictor, codebert: CodeDefectDetector) -> None:
    print("\n" + "=" * 80)
    print("JEU DE 6 CAS TESTS RÉALISTES (niveau étudiant Python)")
    print("=" * 80)

    correct_baseline = 0
    correct_codebert = 0

    for index, case in enumerate(TEST_CASES, start=1):
        code = case["code"]
        expected = case["expected"]

        baseline_result = baseline.predict(code)
        start = time.perf_counter()
        codebert_result = codebert.predict(code, explain_lines=False, top_k=3)
        codebert_ms = (time.perf_counter() - start) * 1000.0

        baseline_ok = baseline_result["predicted_label"] == expected
        codebert_ok = codebert_result["predicted_label"] == expected
        correct_baseline += int(baseline_ok)
        correct_codebert += int(codebert_ok)

        print("\n" + "-" * 80)
        print(f"CAS {index}/6 — {case['title']} — attendu : {expected}")
        print("-" * 80)
        print("Code testé :")
        print(format_code_block(code))
        print()
        print(
            f"Baseline : {baseline_result['predicted_label']} "
            f"(confiance {baseline_result['confidence']:.2%}, "
            f"{'OK' if baseline_ok else 'ERREUR'})"
        )
        print(
            f"CodeBERT : {codebert_result['predicted_label']} "
            f"(confiance {codebert_result['confidence']:.2%}, "
            f"{'OK' if codebert_ok else 'ERREUR'}, "
            f"temps d'inférence {codebert_ms:.1f} ms)"
        )
        print("Top-3 probabilités CodeBERT :")
        for rank, item in enumerate(codebert_result["top_predictions"], start=1):
            print(f"  {rank}. {item['label']:<16} {item['score']:.2%}")

    total = len(TEST_CASES)
    print("\n" + "=" * 80)
    print(
        f"Résumé des 6 cas : Baseline {correct_baseline}/{total} corrects, "
        f"CodeBERT {correct_codebert}/{total} corrects."
    )
    print("=" * 80)


def print_comparison(code: str, baseline_result: dict, codebert_result: dict, codebert_ms: float) -> None:
    print("\n" + "-" * 64)
    print(f"{'Résultat':<12}{'Baseline':>22}{'CodeBERT':>28}")
    print("-" * 64)
    print(
        f"{'Prédiction':<12}"
        f"{baseline_result['predicted_label']:>22}"
        f"{codebert_result['predicted_label']:>28}"
    )
    print(
        f"{'Confiance':<12}"
        f"{baseline_result['confidence']:>21.2%} "
        f"{codebert_result['confidence']:>27.2%}"
    )
    print(f"{'Temps':<12}{'':>22}{codebert_ms:>24.1f} ms")
    print("-" * 64)
    print(f"{'Classe':<18}{'Baseline':>21}{'CodeBERT':>23}")
    print("-" * 64)
    for label in LABEL_ORDER:
        b_prob = baseline_result["probabilities"][label]
        c_prob = codebert_result["probabilities"][label]
        b_marker = " *" if label == baseline_result["predicted_label"] else "  "
        c_marker = " *" if label == codebert_result["predicted_label"] else ""
        print(
            f"{label:<18}"
            f"{b_prob:>18.2%}{b_marker} "
            f"{c_prob:>20.2%}{c_marker}"
        )
    print("-" * 64)
    print("* = classe prédite")


def analyze_interactive_code(
    code: str, baseline: BaselinePredictor, codebert: CodeDefectDetector
) -> None:
    if not code.strip():
        print("Aucun code saisi, analyse ignorée.")
        return

    baseline_result = baseline.predict(code)
    start = time.perf_counter()
    codebert_result = codebert.predict(code, explain_lines=False, top_k=3)
    codebert_ms = (time.perf_counter() - start) * 1000.0

    print("\nCode analysé :")
    print(format_code_block(code))
    print_comparison(code, baseline_result, codebert_result, codebert_ms)


def run_interactive(baseline: BaselinePredictor, codebert: CodeDefectDetector) -> None:
    print("\n" + "=" * 80)
    print("MODE INTERACTIF")
    print("Collez votre code Python (plusieurs lignes), puis tapez END seul sur une ligne.")
    print("Tapez quit seul sur une ligne pour quitter.")
    print("=" * 80)

    while True:
        print()
        lines: list[str] = []
        print("Saisissez votre code Python :")
        while True:
            prompt = "py> " if not lines else "... "
            try:
                line = input(prompt)
            except EOFError:
                print("\nFin de l'entrée détectée, fermeture.")
                return
            except KeyboardInterrupt:
                print("\nFermeture.")
                return

            stripped = line.strip()
            if stripped.lower() == "quit":
                print("Au revoir.")
                return
            if stripped == "END":
                break
            lines.append(line)

        code = "\n".join(lines)
        try:
            analyze_interactive_code(code, baseline, codebert)
        except Exception as exc:  # pragma: no cover - garde-fou interactif
            print(f"Erreur pendant l'analyse : {exc}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Test manuel comparatif Baseline vs CodeBERT pour la détection d'erreurs Python."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--interactive",
        action="store_true",
        help="Force le mode interactif après les 6 cas tests.",
    )
    group.add_argument(
        "--no-interactive",
        action="store_true",
        help="N'entre jamais en mode interactif.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    args = parse_args(argv)

    try:
        baseline, codebert = load_models()
    except FileNotFoundError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    run_test_cases(baseline, codebert)

    if args.interactive:
        print("\nMode interactif forcé par --interactive.")
        run_interactive(baseline, codebert)
    elif not args.no_interactive and sys.stdin.isatty():
        run_interactive(baseline, codebert)
    else:
        print("\nMode non interactif détecté : sortie sans attendre de saisie.")
        print("Pour analyser votre propre code : python src/manual_test.py --interactive")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
