import json
import os
import time
<<<<<<< HEAD
=======
from pathlib import Path
>>>>>>> origin/ai-project

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline

SEED = 42
<<<<<<< HEAD
DATA_DIR = "data/processed"
MODEL_PATH = "models/baseline/tfidf_logreg.joblib"
METRICS_PATH = "results/baseline_metrics.json"
=======
ML_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = str(ML_ROOT / "data" / "processed")
MODEL_PATH = str(ML_ROOT / "models" / "baseline" / "tfidf_logreg.joblib")
METRICS_PATH = str(ML_ROOT / "results" / "baseline_metrics.json")
>>>>>>> origin/ai-project

LABELS = {
    0: "clean",
    1: "syntax_error",
    2: "name_error",
    3: "type_error",
    4: "index_key_error",
    5: "logic_bug",
}
LABEL_NAMES = [LABELS[i] for i in range(len(LABELS))]


def load_split(name: str) -> pd.DataFrame:
    path = os.path.join(DATA_DIR, f"{name}.csv")
    df = pd.read_csv(path, encoding="utf-8")
    required = {"code", "label_id", "label"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes dans {path}: {sorted(missing)}")
    return df


def compute_metrics(y_true, y_pred) -> dict:
    report = classification_report(
        y_true,
        y_pred,
        labels=list(LABELS.keys()),
        target_names=LABEL_NAMES,
        output_dict=True,
        zero_division=0,
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "precision_weighted": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_weighted": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "classification_report": report,
    }


def build_pipeline(analyzer: str, ngram_range: tuple[int, int], max_features: int = 30000) -> Pipeline:
    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer=analyzer,
                ngram_range=ngram_range,
                max_features=max_features,
                sublinear_tf=True,
            ),
        ),
        (
            "clf",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=SEED,
            ),
        ),
    ])


def main() -> None:
<<<<<<< HEAD
    os.makedirs("models/baseline", exist_ok=True)
    os.makedirs("results", exist_ok=True)
=======
    os.makedirs(ML_ROOT / "models" / "baseline", exist_ok=True)
    os.makedirs(ML_ROOT / "results", exist_ok=True)
>>>>>>> origin/ai-project

    train_df = load_split("train")
    val_df = load_split("val")
    test_df = load_split("test")

    print(f"Chargement terminé -> train={len(train_df)}, val={len(val_df)}, test={len(test_df)}")

    X_train, y_train = train_df["code"].astype(str), train_df["label_id"].astype(int)
    X_val, y_val = val_df["code"].astype(str), val_df["label_id"].astype(int)
    X_test, y_test = test_df["code"].astype(str), test_df["label_id"].astype(int)

    # Comparaison de deux représentations TF-IDF, sélection du meilleur modèle sur val (F1 macro)
    candidates = [
        {"name": "char_wb_2_5", "analyzer": "char_wb", "ngram_range": (2, 5), "max_features": 30000},
        {"name": "word_1_2", "analyzer": "word", "ngram_range": (1, 2), "max_features": 30000},
    ]

    best_model = None
    best_name = None
    best_val_f1 = -1.0
    best_val_metrics = None
    candidate_results = {}

    for cfg in candidates:
        print(f"\nEntraînement baseline [{cfg['name']}]...")
        t0 = time.time()
        model = build_pipeline(cfg["analyzer"], cfg["ngram_range"], cfg["max_features"])
        model.fit(X_train, y_train)
        val_pred = model.predict(X_val)
        val_metrics = compute_metrics(y_val, val_pred)
        elapsed = time.time() - t0
        candidate_results[cfg["name"]] = {
            "config": {**cfg, "ngram_range": list(cfg["ngram_range"])},
            "val_f1_macro": val_metrics["f1_macro"],
            "val_accuracy": val_metrics["accuracy"],
            "train_seconds": round(elapsed, 2),
        }
        print(
            f"[{cfg['name']}] val accuracy={val_metrics['accuracy']:.4f}, "
            f"val f1_macro={val_metrics['f1_macro']:.4f} ({elapsed:.1f}s)"
        )
        if val_metrics["f1_macro"] > best_val_f1:
            best_val_f1 = val_metrics["f1_macro"]
            best_model = model
            best_name = cfg["name"]
            best_val_metrics = val_metrics

    print(f"\nMeilleur modèle retenu sur val : {best_name} (f1_macro={best_val_f1:.4f})")

    val_pred = best_model.predict(X_val)
    test_pred = best_model.predict(X_test)
    # Recalcul propre des métriques du meilleur modèle (mêmes prédictions)
    val_metrics = compute_metrics(y_val, val_pred)
    test_metrics = compute_metrics(y_test, test_pred)

    joblib.dump(best_model, MODEL_PATH)

    output = {
        "model": "TfidfVectorizer + LogisticRegression",
        "best_candidate": best_name,
        "best_config": next(c for c in candidates if c["name"] == best_name),
        "candidates_val": candidate_results,
        "val": val_metrics,
        "test": test_metrics,
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print("\n=== Résultats BASELINE ===")
    for split_name, metrics in [("VAL", val_metrics), ("TEST", test_metrics)]:
        print(f"\n{split_name}:")
        print(f"  Accuracy           : {metrics['accuracy']:.4f}")
        print(f"  Precision (macro)  : {metrics['precision_macro']:.4f}")
        print(f"  Precision (weighted): {metrics['precision_weighted']:.4f}")
        print(f"  Recall (macro)     : {metrics['recall_macro']:.4f}")
        print(f"  Recall (weighted)  : {metrics['recall_weighted']:.4f}")
        print(f"  F1 (macro)         : {metrics['f1_macro']:.4f}")
        print(f"  F1 (weighted)      : {metrics['f1_weighted']:.4f}")
        print("\nClassification report:")
        print(
            classification_report(
                y_test if split_name == "TEST" else y_val,
                test_pred if split_name == "TEST" else val_pred,
                labels=list(LABELS.keys()),
                target_names=LABEL_NAMES,
                digits=4,
                zero_division=0,
            )
        )

    print(f"Modèle sauvegardé : {MODEL_PATH}")
    print(f"Métriques sauvegardées : {METRICS_PATH}")


if __name__ == "__main__":
    main()
