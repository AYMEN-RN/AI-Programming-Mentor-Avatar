import json
import os
import re
import time
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

LABELS = {
    0: "clean",
    1: "syntax_error",
    2: "name_error",
    3: "type_error",
    4: "index_key_error",
    5: "logic_bug",
}
LABEL_TO_ID = {v: k for k, v in LABELS.items()}
MODEL_NAME = "microsoft/codebert-base"
MIN_LINE_DROP = 0.02


class CodeDefectDetector:
    """Détecteur de défauts Python basé sur CodeBERT fine-tuné."""

    def __init__(
        self,
        model_dir: str = "models/codebert_python",
        device: str | None = None,
        max_length: int = 256,
    ):
        self.model_dir = model_dir
        self.max_length = int(max_length)
        self.model_name = MODEL_NAME

        # Résoudre le chemin si le script est lancé depuis un autre dossier
        if not os.path.isdir(model_dir):
            candidate = Path(__file__).resolve().parent.parent / model_dir
            if candidate.is_dir():
                self.model_dir = str(candidate)

        if device == "cpu":
            resolved_device = "cpu"
        elif device is not None:
            resolved_device = device
        else:
            resolved_device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = torch.device(resolved_device)

        if self.device.type == "cuda" and not torch.cuda.is_available():
            self.device = torch.device("cpu")

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_dir)
        self.model.to(self.device)
        self.model.eval()

        # Calibration optionnelle issue de src/calibrate_threshold.py
        self.clean_multiplier = 1.0
        calibration_path = Path(__file__).resolve().parent.parent / "results" / "calibration_eval.json"
        if calibration_path.is_file():
            try:
                with open(calibration_path, encoding="utf-8") as f:
                    calibration = json.load(f)
                if calibration.get("apply_to_detector"):
                    factor = float(calibration.get("selected_clean_multiplier", 1.0))
                    if factor > 0:
                        self.clean_multiplier = factor
            except Exception:
                self.clean_multiplier = 1.0

    def _predict_proba_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, len(LABELS)), dtype=float)
        encodings = self.tokenizer(
            texts,
            truncation=True,
            max_length=self.max_length,
            padding=True,
            return_tensors="pt",
        )
        encodings = {k: v.to(self.device) for k, v in encodings.items()}
        with torch.no_grad():
            if self.device.type == "cuda":
                with torch.autocast("cuda", dtype=torch.float16):
                    logits = self.model(**encodings).logits
            else:
                logits = self.model(**encodings).logits
            probs = torch.softmax(logits.float(), dim=-1).cpu().numpy()
        if self.clean_multiplier != 1.0:
            probs = probs.copy()
            probs[:, 0] *= self.clean_multiplier
            probs = probs / probs.sum(axis=1, keepdims=True)
        return probs

    def _is_truncated(self, code: str) -> bool:
        token_ids = self.tokenizer(code, add_special_tokens=True, truncation=False)["input_ids"]
        return len(token_ids) > self.max_length

    def _suspected_lines(self, code: str, predicted_id: int, predicted_prob: float) -> list[int]:
        lines = code.splitlines()
        candidates: list[int] = []
        for idx, line in enumerate(lines):
            if not line.strip():
                continue
            if re.match(r"^\s*(async\s+)?def\b", line):
                continue
            candidates.append(idx)
        if not candidates:
            return []

        occluded_texts = []
        for idx in candidates:
            masked_lines = lines.copy()
            masked_lines[idx] = ""
            occluded_texts.append("\n".join(masked_lines))

        occluded_probs = self._predict_proba_texts(occluded_texts)
        drops = predicted_prob - occluded_probs[:, predicted_id]

        ranked = sorted(
            ((float(drop), idx) for drop, idx in zip(drops, candidates)),
            key=lambda item: item[0],
            reverse=True,
        )
        selected = [idx + 1 for drop, idx in ranked[:2] if drop > MIN_LINE_DROP]
        if not selected and ranked:
            selected = [ranked[0][1] + 1]
        return selected

    def predict(self, code: str, explain_lines: bool = True, top_k: int = 3) -> dict:
        if not isinstance(code, str) or not code.strip():
            raise ValueError("Le paramètre 'code' doit être une chaîne Python non vide.")

        truncated = self._is_truncated(code)
        probs = self._predict_proba_texts([code])[0]

        predicted_id = int(np.argmax(probs))
        predicted_label = LABELS[predicted_id]
        confidence = float(probs[predicted_id])
        has_defect = predicted_label != "clean"

        suspected_lines: list[int] = []
        if has_defect and explain_lines:
            suspected_lines = self._suspected_lines(code, predicted_id, confidence)

        k = max(1, min(int(top_k), len(LABELS)))
        order = np.argsort(probs)[::-1][:k]
        top_predictions = [
            {"label": LABELS[int(idx)], "score": float(probs[int(idx)])}
            for idx in order
        ]

        return {
            "has_defect": bool(has_defect),
            "predicted_label": predicted_label,
            "confidence": round(confidence, 4),
            "top_predictions": top_predictions,
            "probabilities": {
                LABELS[i]: float(probs[i]) for i in range(len(LABELS))
            },
            "suspected_lines": suspected_lines,
            "truncated": bool(truncated),
            "model_name": self.model_name,
            "device": str(self.device),
        }


if __name__ == "__main__":
    examples = [
        (
            "clean",
            "def add(a, b):\n    return a + b\n",
        ),
        (
            "syntax_error",
            "def add(a, b:\n    return a + b\n",
        ),
        (
            "index_key_error",
            "def get_last(arr):\n    return arr[len(arr)]\n",
        ),
    ]

    detector = CodeDefectDetector()
    print(f"Modèle chargé sur : {detector.device}")
    for name, code in examples:
        start = time.perf_counter()
        result = detector.predict(code)
        elapsed = time.perf_counter() - start
        print(f"\n=== Exemple : {name} (temps d'inférence : {elapsed:.3f}s) ===")
        print(json.dumps(result, indent=2, ensure_ascii=False))
