import json
import os
import sys

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score, recall_score
from torch.utils.data import DataLoader
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
)

MODEL_DIR = "models/codebert_python"
MAX_LENGTH = 256
BATCH_SIZE = 16
OUTPUT_PATH = "results/calibration_eval.json"

LABELS = {
    0: "clean",
    1: "syntax_error",
    2: "name_error",
    3: "type_error",
    4: "index_key_error",
    5: "logic_bug",
}
FACTORS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5, 1.75, 2.0, 2.5]


def load_split(name: str) -> pd.DataFrame:
    return pd.read_csv(f"data/processed/{name}.csv", encoding="utf-8")


def predict_proba(df: pd.DataFrame, model, tokenizer, device: torch.device) -> np.ndarray:
    encodings = tokenizer(
        df["code"].astype(str).tolist(),
        truncation=True,
        max_length=MAX_LENGTH,
        padding=False,
    )
    from datasets import Dataset
    ds = Dataset.from_dict({
        "input_ids": encodings["input_ids"],
        "attention_mask": encodings["attention_mask"],
    })
    loader = DataLoader(ds, batch_size=BATCH_SIZE, shuffle=False, collate_fn=DataCollatorWithPadding(tokenizer=tokenizer))
    model.eval()
    all_probs = []
    with torch.no_grad():
        for batch in loader:
            batch = {k: v.to(device) for k, v in batch.items()}
            if device.type == "cuda":
                with torch.autocast("cuda", dtype=torch.float16):
                    logits = model(**batch).logits
            else:
                logits = model(**batch).logits
            probs = torch.softmax(logits.float(), dim=-1).cpu().numpy()
            all_probs.append(probs)
    return np.concatenate(all_probs, axis=0)


def metrics_at_factor(y_true: np.ndarray, base_probs: np.ndarray, factor: float) -> dict:
    probs = base_probs.copy()
    probs[:, 0] *= factor
    probs = probs / probs.sum(axis=1, keepdims=True)
    y_pred = probs.argmax(axis=1)
    y_true_bin = (y_true != 0).astype(int)
    y_pred_bin = (y_pred != 0).astype(int)
    return {
        "factor": float(factor),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "defective_recall": float(recall_score(y_true_bin, y_pred_bin, zero_division=0)),
        "clean_recall": float(recall_score(1 - y_true_bin, 1 - y_pred_bin, zero_division=0)),
        "bug_recall_macro": float(
            recall_score(y_true, y_pred, labels=[1, 2, 3, 4, 5], average="macro", zero_division=0)
        ),
    }


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    os.makedirs("results", exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Chargement du modèle CodeBERT sur : {device}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR)
    model.to(device)

    val_df = load_split("val")
    test_df = load_split("test")
    y_val = val_df["label_id"].astype(int).to_numpy()
    y_test = test_df["label_id"].astype(int).to_numpy()

    print("Calcul des probabilités sur val et test...")
    val_probs = predict_proba(val_df, model, tokenizer, device)
    test_probs = predict_proba(test_df, model, tokenizer, device)

    grid_val = [metrics_at_factor(y_val, val_probs, f) for f in FACTORS]
    base_val = next(m for m in grid_val if abs(m["factor"] - 1.0) < 1e-9)
    # Meilleur facteur sur val ; à égalité, préférer le plus proche de 1.0
    best_val = max(
        grid_val,
        key=lambda m: (m["f1_macro"], -abs(m["factor"] - 1.0)),
    )
    best_factor = best_val["factor"]
    base_test = metrics_at_factor(y_test, test_probs, 1.0)
    best_test = metrics_at_factor(y_test, test_probs, best_factor)

    improves_val = best_val["f1_macro"] > base_val["f1_macro"] + 1e-6
    degrades_bug_recall = best_val["defective_recall"] < base_val["defective_recall"] - 1e-6
    apply_to_detector = bool(improves_val and not degrades_bug_recall)

    result = {
        "method": "multiplicative_factor_on_clean_probability_with_renormalization",
        "best_factor": best_factor,
        "improves_val_f1_macro": bool(improves_val),
        "degrades_bug_recall": bool(degrades_bug_recall),
        "apply_to_detector": apply_to_detector,
        "selected_clean_multiplier": best_factor if apply_to_detector else 1.0,
        "base_val": base_val,
        "best_val": best_val,
        "base_test": base_test,
        "test_with_best_factor": best_test,
        "grid_val": grid_val,
    }
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print("\n=== Calibration du facteur multiplicatif sur P(clean) ===")
    print(f"Base (factor=1.0)  val : f1_macro={base_val['f1_macro']:.4f}, "
          f"acc={base_val['accuracy']:.4f}, defective_recall={base_val['defective_recall']:.4f}, "
          f"clean_recall={base_val['clean_recall']:.4f}")
    print(f"Meilleur facteur   val : factor={best_factor}, f1_macro={best_val['f1_macro']:.4f}, "
          f"acc={best_val['accuracy']:.4f}, defective_recall={best_val['defective_recall']:.4f}, "
          f"clean_recall={best_val['clean_recall']:.4f}")
    print(f"Base (factor=1.0)  test: f1_macro={base_test['f1_macro']:.4f}, "
          f"acc={base_test['accuracy']:.4f}, defective_recall={base_test['defective_recall']:.4f}, "
          f"clean_recall={base_test['clean_recall']:.4f}")
    print(f"Avec facteur {best_factor} test: f1_macro={best_test['f1_macro']:.4f}, "
          f"acc={best_test['accuracy']:.4f}, defective_recall={best_test['defective_recall']:.4f}, "
          f"clean_recall={best_test['clean_recall']:.4f}")
    print(f"Appliqué par défaut dans detector.py : {apply_to_detector}")
    print(f"Résultat sauvegardé : {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
