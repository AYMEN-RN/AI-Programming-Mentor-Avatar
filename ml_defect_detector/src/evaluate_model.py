import json
import os
import sys
from collections import Counter

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    precision_score,
    recall_score,
)
from torch.utils.data import DataLoader
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
)

SEED = 42
DATA_PATH = "data/processed/test.csv"
BASELINE_PATH = "models/baseline/tfidf_logreg.joblib"
CODEBERT_DIR = "models/codebert_python"
HISTORY_PATH = "results/codebert_history.json"
BINARY_PATH = "results/binary_eval_summary.json"
ERROR_ANALYSIS_PATH = "results/error_analysis.md"

MAX_LENGTH = 256
BATCH_SIZE = 16

LABELS = {
    0: "clean",
    1: "syntax_error",
    2: "name_error",
    3: "type_error",
    4: "index_key_error",
    5: "logic_bug",
}
LABEL_NAMES = [LABELS[i] for i in range(len(LABELS))]


def global_metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "precision_weighted": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_weighted": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }


def report_dict(y_true, y_pred) -> dict:
    return classification_report(
        y_true,
        y_pred,
        labels=list(LABELS.keys()),
        target_names=LABEL_NAMES,
        output_dict=True,
        zero_division=0,
    )


def report_text(y_true, y_pred) -> str:
    return classification_report(
        y_true,
        y_pred,
        labels=list(LABELS.keys()),
        target_names=LABEL_NAMES,
        digits=4,
        zero_division=0,
    )


def predict_baseline(model, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    X = df["code"].astype(str)
    pred = model.predict(X).astype(int)
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(X)
        confidence = proba.max(axis=1)
    else:
        confidence = np.ones(len(pred), dtype=float)
    return pred, confidence


def predict_codebert(model, tokenizer, df: pd.DataFrame, device: torch.device) -> tuple[np.ndarray, np.ndarray]:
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
    collator = DataCollatorWithPadding(tokenizer=tokenizer)
    loader = DataLoader(ds, batch_size=BATCH_SIZE, shuffle=False, collate_fn=collator)
    model.eval()
    all_preds, all_conf = [], []
    with torch.no_grad():
        for batch in loader:
            batch = {k: v.to(device) for k, v in batch.items()}
            if device.type == "cuda":
                with torch.autocast("cuda", dtype=torch.float16):
                    logits = model(**batch).logits
            else:
                logits = model(**batch).logits
            probs = torch.softmax(logits.float(), dim=-1).cpu().numpy()
            all_preds.append(probs.argmax(axis=-1))
            all_conf.append(probs.max(axis=-1))
    return np.concatenate(all_preds), np.concatenate(all_conf)


def save_confusion_plots(y_true, y_pred, model_name: str, out_path: str) -> None:
    cm_raw = confusion_matrix(y_true, y_pred, labels=list(LABELS.keys()))
    row_sums = cm_raw.sum(axis=1, keepdims=True)
    cm_norm = np.divide(cm_raw, row_sums, out=np.zeros_like(cm_raw, dtype=float), where=row_sums != 0)

    fig, axes = plt.subplots(1, 2, figsize=(17, 7))
    sns.heatmap(
        cm_raw,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=LABEL_NAMES,
        yticklabels=LABEL_NAMES,
        ax=axes[0],
        cbar_kws={"label": "Nombre d'exemples"},
    )
    axes[0].set_title(f"{model_name} — Matrice de confusion (comptes bruts)")
    axes[0].set_xlabel("Label prédit")
    axes[0].set_ylabel("Vrai label")
    axes[0].tick_params(axis="x", rotation=35)

    sns.heatmap(
        cm_norm,
        annot=True,
        fmt=".2f",
        cmap="Greens",
        vmin=0.0,
        vmax=1.0,
        xticklabels=LABEL_NAMES,
        yticklabels=LABEL_NAMES,
        ax=axes[1],
        cbar_kws={"label": "Taux (normalisé par ligne)"},
    )
    axes[1].set_title(f"{model_name} — Matrice de confusion (normalisée)")
    axes[1].set_xlabel("Label prédit")
    axes[1].set_ylabel("Vrai label")
    axes[1].tick_params(axis="x", rotation=35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def save_comparison_f1(baseline_report: dict, codebert_report: dict, out_path: str) -> None:
    baseline_f1 = [baseline_report[label]["f1-score"] for label in LABEL_NAMES]
    codebert_f1 = [codebert_report[label]["f1-score"] for label in LABEL_NAMES]

    x = np.arange(len(LABEL_NAMES))
    width = 0.38
    fig, ax = plt.subplots(figsize=(12, 6.5))
    bars1 = ax.bar(x - width / 2, baseline_f1, width, label="Baseline TF-IDF + LogReg", color="#4C72B0")
    bars2 = ax.bar(x + width / 2, codebert_f1, width, label="CodeBERT fine-tuné", color="#DD8452")

    ax.set_title("Comparaison du F1-score par classe sur le jeu de test")
    ax.set_xlabel("Classe")
    ax.set_ylabel("F1-score")
    ax.set_ylim(0, 1.05)
    ax.set_xticks(x)
    ax.set_xticklabels(LABEL_NAMES, rotation=25, ha="right")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend()

    for bars in (bars1, bars2):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def save_training_curves(out_path: str) -> None:
    with open(HISTORY_PATH, encoding="utf-8") as f:
        history = json.load(f)

    epochs = [h["epoch"] for h in history]
    train_loss = [h.get("train_loss") for h in history]
    eval_loss = [h.get("eval_loss") for h in history]
    eval_f1 = [h.get("eval_f1_macro") for h in history]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    axes[0].plot(epochs, train_loss, marker="o", linewidth=2, label="train_loss", color="#4C72B0")
    axes[0].plot(epochs, eval_loss, marker="s", linewidth=2, label="eval_loss", color="#C44E52")
    axes[0].set_title("CodeBERT — Évolution des pertes par époque")
    axes[0].set_xlabel("Époque")
    axes[0].set_ylabel("Loss")
    axes[0].set_xticks(epochs)
    axes[0].grid(True, linestyle="--", alpha=0.35)
    axes[0].legend()

    axes[1].plot(epochs, eval_f1, marker="o", linewidth=2, color="#55A868")
    for ep, val in zip(epochs, eval_f1):
        axes[1].annotate(f"{val:.4f}", (ep, val), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    axes[1].set_title("CodeBERT — Évolution du F1 macro sur validation")
    axes[1].set_xlabel("Époque")
    axes[1].set_ylabel("eval_f1_macro")
    axes[1].set_xticks(epochs)
    axes[1].set_ylim(0, 1.0)
    axes[1].grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def binary_summary(y_true_ids, y_pred_ids) -> dict:
    y_true_bin = (np.asarray(y_true_ids) != 0).astype(int)
    y_pred_bin = (np.asarray(y_pred_ids) != 0).astype(int)
    cm = confusion_matrix(y_true_bin, y_pred_bin, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    return {
        "accuracy": float(accuracy_score(y_true_bin, y_pred_bin)),
        "precision": float(precision_score(y_true_bin, y_pred_bin, zero_division=0)),
        "recall": float(recall_score(y_true_bin, y_pred_bin, zero_division=0)),
        "f1": float(f1_score(y_true_bin, y_pred_bin, zero_division=0)),
        "precision_macro": float(precision_score(y_true_bin, y_pred_bin, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true_bin, y_pred_bin, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true_bin, y_pred_bin, average="macro", zero_division=0)),
        "precision_weighted": float(precision_score(y_true_bin, y_pred_bin, average="weighted", zero_division=0)),
        "recall_weighted": float(recall_score(y_true_bin, y_pred_bin, average="weighted", zero_division=0)),
        "f1_weighted": float(f1_score(y_true_bin, y_pred_bin, average="weighted", zero_division=0)),
        "confusion_matrix": {"tn_clean_as_clean": int(tn), "fp_clean_pred_defective": int(fp), "fn_defective_pred_clean": int(fn), "tp_defective_as_defective": int(tp)},
        "clean_recall": float(tn / (tn + fp)) if (tn + fp) else 0.0,
        "defective_recall": float(tp / (tp + fn)) if (tp + fn) else 0.0,
    }


def code_excerpt(code: str, max_lines: int = 9, max_chars: int = 600) -> str:
    lines = str(code).splitlines()[:max_lines]
    excerpt = "\n".join(lines)
    if len(excerpt) > max_chars:
        excerpt = excerpt[:max_chars] + "\n# ... (tronqué)"
    elif len(str(code).splitlines()) > max_lines:
        excerpt += "\n# ... (tronqué)"
    return excerpt


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    os.makedirs("results", exist_ok=True)
    df = pd.read_csv(DATA_PATH, encoding="utf-8")
    required = {"id", "code", "label_id", "label", "subtype"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes dans {DATA_PATH}: {sorted(missing)}")
    y_true = df["label_id"].astype(int).to_numpy()
    print(f"Jeu de test chargé : {len(df)} exemples ({DATA_PATH})")

    # Baseline
    baseline = joblib.load(BASELINE_PATH)
    y_pred_base, conf_base = predict_baseline(baseline, df)
    base_metrics = global_metrics(y_true, y_pred_base)
    base_report_dict = report_dict(y_true, y_pred_base)
    base_report_text = report_text(y_true, y_pred_base)

    # CodeBERT
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Inférence CodeBERT sur : {device}" + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda" else ""))
    tokenizer = AutoTokenizer.from_pretrained(CODEBERT_DIR)
    codebert_model = AutoModelForSequenceClassification.from_pretrained(CODEBERT_DIR)
    codebert_model.to(device)
    y_pred_cb, conf_cb = predict_codebert(codebert_model, tokenizer, df, device)
    cb_metrics = global_metrics(y_true, y_pred_cb)
    cb_report_dict = report_dict(y_true, y_pred_cb)
    cb_report_text = report_text(y_true, y_pred_cb)

    print("\n" + "=" * 78)
    print("RAPPORT COMPLET PAR CLASSE — BASELINE (TF-IDF + LogisticRegression)")
    print("=" * 78)
    print(base_report_text)
    print("Métriques globales BASELINE :")
    for k, v in base_metrics.items():
        print(f"  {k:20s}: {v:.4f}")

    print("\n" + "=" * 78)
    print("RAPPORT COMPLET PAR CLASSE — CODEBERT")
    print("=" * 78)
    print(cb_report_text)
    print("Métriques globales CODEBERT :")
    for k, v in cb_metrics.items():
        print(f"  {k:20s}: {v:.4f}")

    # Graphiques
    save_confusion_plots(y_true, y_pred_base, "Baseline", "results/confusion_matrix_baseline.png")
    save_confusion_plots(y_true, y_pred_cb, "CodeBERT", "results/confusion_matrix_codebert.png")
    save_comparison_f1(base_report_dict, cb_report_dict, "results/model_comparison_f1.png")
    save_training_curves("results/codebert_training_curves.png")
    print("\nGraphiques sauvegardés (300 dpi) :")
    for p in [
        "results/confusion_matrix_baseline.png",
        "results/confusion_matrix_codebert.png",
        "results/model_comparison_f1.png",
        "results/codebert_training_curves.png",
    ]:
        print(f"  - {p}")

    # Évaluation binaire clean vs defective
    binary = {
        "definition": {
            "clean": 0,
            "defective": 1,
            "mapping": "clean (label_id=0) vs defective (label_id in {1,2,3,4,5})",
        },
        "baseline": binary_summary(y_true, y_pred_base),
        "codebert": binary_summary(y_true, y_pred_cb),
    }
    with open(BINARY_PATH, "w", encoding="utf-8") as f:
        json.dump(binary, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 78)
    print("RÉSUMÉ BINAIRE — clean vs defective")
    print("=" * 78)
    for name in ["baseline", "codebert"]:
        b = binary[name]
        print(
            f"{name.upper():8s}: accuracy={b['accuracy']:.4f}, precision={b['precision']:.4f}, "
            f"recall={b['recall']:.4f}, f1={b['f1']:.4f}, clean_recall={b['clean_recall']:.4f}, "
            f"defective_recall={b['defective_recall']:.4f}, cm={b['confusion_matrix']}"
        )
    print(f"Résumé binaire sauvegardé : {BINARY_PATH}")

    # Analyse qualitative des erreurs CodeBERT
    errors = df.copy()
    errors["pred_id"] = y_pred_cb
    errors["pred_label"] = [LABELS[int(i)] for i in y_pred_cb]
    errors["confidence"] = conf_cb
    errors["correct"] = errors["label_id"] == errors["pred_id"]
    wrong = errors[~errors["correct"]].copy()
    wrong["_row_idx"] = wrong.index

    pair_counts = (
        wrong.groupby(["label", "pred_label"]).size().reset_index(name="count")
        .sort_values("count", ascending=False)
        .reset_index(drop=True)
    )
    print("\n" + "=" * 78)
    print("PRINCIPALES PAIRES DE CONFUSION CODEBERT (vrai_label -> label_prédit)")
    print("=" * 78)
    print(pair_counts.head(15).to_string(index=False))

    print("\n" + "=" * 78)
    print("OBSERVATIONS SUR LES ERREURS DE LA CLASSE clean (CodeBERT)")
    print("=" * 78)
    clean_rows = errors[errors["label"] == "clean"]
    clean_wrong = clean_rows[~clean_rows["correct"]]
    clean_pred_dist = clean_wrong["pred_label"].value_counts()
    print(f"Exemples clean dans test : {len(clean_rows)}")
    print(f"Correctement classés clean : {int(clean_rows['correct'].sum())} ({clean_rows['correct'].mean():.4f})")
    print(f"Mal classés comme défectueux : {len(clean_wrong)} ({len(clean_wrong) / len(clean_rows):.4f})")
    print("Répartition des prédictions erronées pour clean :")
    print(clean_pred_dist.to_string())
    if len(clean_wrong) > 0:
        print(f"Confiance moyenne sur les erreurs clean : {clean_wrong['confidence'].mean():.4f}")

    # Sélection de 12 exemples : 4 clean + 4 logic_bug + 4 name_error (les plus confiants)
    groups = ["clean", "logic_bug", "name_error"]
    selected_parts = []
    for label in groups:
        part = wrong[wrong["label"] == label].sort_values("confidence", ascending=False).head(4)
        selected_parts.append(part)
    selected = pd.concat(selected_parts, ignore_index=True)
    if len(selected) < 12:
        extra = (
            wrong[~wrong["_row_idx"].isin(selected["_row_idx"])]
            .sort_values("confidence", ascending=False)
            .head(12 - len(selected))
        )
        selected = pd.concat([selected, extra], ignore_index=True)
    selected = selected.head(12).drop(columns=["_row_idx"], errors="ignore")

    # Rapport Markdown
    md_lines = []
    md_lines.append("# Analyse qualitative des erreurs — CodeBERT\n")
    md_lines.append(f"Jeu de test : `{DATA_PATH}` ({len(df)} exemples).\n")

    md_lines.append("## 1. Métriques globales sur le test\n")
    md_lines.append("| Modèle | Accuracy | Precision macro | Recall macro | F1 macro | F1 weighted |")
    md_lines.append("|---|---:|---:|---:|---:|---:|")
    md_lines.append(
        f"| Baseline | {base_metrics['accuracy']:.4f} | {base_metrics['precision_macro']:.4f} | "
        f"{base_metrics['recall_macro']:.4f} | {base_metrics['f1_macro']:.4f} | {base_metrics['f1_weighted']:.4f} |"
    )
    md_lines.append(
        f"| CodeBERT | {cb_metrics['accuracy']:.4f} | {cb_metrics['precision_macro']:.4f} | "
        f"{cb_metrics['recall_macro']:.4f} | {cb_metrics['f1_macro']:.4f} | {cb_metrics['f1_weighted']:.4f} |\n"
    )

    md_lines.append("## 2. Évaluation binaire clean vs defective\n")
    md_lines.append("| Modèle | Accuracy | Precision | Recall | F1 | Clean recall | Defective recall |")
    md_lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for name in ["baseline", "codebert"]:
        b = binary[name]
        md_lines.append(
            f"| {name.capitalize()} | {b['accuracy']:.4f} | {b['precision']:.4f} | {b['recall']:.4f} | "
            f"{b['f1']:.4f} | {b['clean_recall']:.4f} | {b['defective_recall']:.4f} |"
        )
    md_lines.append("")
    bc = binary["codebert"]
    md_lines.append(
        f"Matrice binaire CodeBERT : TN={bc['confusion_matrix']['tn_clean_as_clean']}, "
        f"FP={bc['confusion_matrix']['fp_clean_pred_defective']}, "
        f"FN={bc['confusion_matrix']['fn_defective_pred_clean']}, "
        f"TP={bc['confusion_matrix']['tp_defective_as_defective']}.\n"
    )

    md_lines.append("## 3. Paires de confusion les plus fréquentes (CodeBERT)\n")
    md_lines.append("| Vrai label | Label prédit | Nombre | Part des erreurs |")
    md_lines.append("|---|---|---:|---:|")
    total_errors = max(len(wrong), 1)
    for _, row in pair_counts.head(20).iterrows():
        md_lines.append(
            f"| {row['label']} | {row['pred_label']} | {int(row['count'])} | {row['count'] / total_errors:.1%} |"
        )
    md_lines.append("")

    md_lines.append("## 4. Analyse des erreurs sur la classe `clean`\n")
    md_lines.append(
        f"- Exemples `clean` dans le test : **{len(clean_rows)}**\n"
        f"- Correctement prédits `clean` : **{int(clean_rows['correct'].sum())}** "
        f"({clean_rows['correct'].mean():.2%})\n"
        f"- Mal classés comme défectueux : **{len(clean_wrong)}** "
        f"({len(clean_wrong) / len(clean_rows):.2%})\n"
    )
    md_lines.append("Répartition des fausses prédictions sur les exemples `clean` :\n")
    md_lines.append("| Label prédit | Nombre |")
    md_lines.append("|---|---:|")
    for pred_lbl, cnt in clean_pred_dist.items():
        md_lines.append(f"| {pred_lbl} | {int(cnt)} |")
    md_lines.append("")
    if len(clean_wrong) > 0:
        top_clean_pair = (
            clean_wrong.groupby("pred_label").size().sort_values(ascending=False).index[0]
        )
        md_lines.append(
            f"La confusion dominante pour `clean` est `clean -> {top_clean_pair}`. "
            f"Le rappel binaire `clean` de CodeBERT est de {bc['clean_recall']:.4f}, "
            f"ce qui indique que le modèle confond surtout certains codes sains avec des bugs "
            f"plutôt que de manquer des bugs flagrants.\n"
        )

    md_lines.append("## 5. Douze exemples concrets mal classés (CodeBERT)\n")
    md_lines.append(
        "Les exemples sont regroupés par vrai label (`clean`, `logic_bug`, `name_error`), "
        "en priorisant les erreurs à plus forte confiance.\n"
    )
    for idx, (_, row) in enumerate(selected.iterrows(), start=1):
        md_lines.append(f"### Exemple {idx}\n")
        md_lines.append(f"- **id** : `{row['id']}`")
        md_lines.append(f"- **func_id** : `{row.get('func_id', 'N/A')}`")
        md_lines.append(f"- **vrai_label** : `{row['label']}`")
        md_lines.append(f"- **subtype** : `{row['subtype']}`")
        md_lines.append(f"- **label_prédit** : `{row['pred_label']}`")
        md_lines.append(f"- **score de confiance** : {row['confidence']:.4f} ({row['confidence']:.1%})")
        md_lines.append(f"- **extrait de code** :\n")
        md_lines.append("```python")
        md_lines.append(code_excerpt(row["code"]))
        md_lines.append("```\n")

    md_lines.append("## 6. Observations globales\n")
    md_lines.append(
        "- CodeBERT améliore nettement l'Accuracy et le F1 macro par rapport au baseline TF-IDF + LogReg.\n"
        "- La classe `clean` reste la plus difficile : le modèle produit relativement peu de faux positifs "
        "sur les erreurs (bonne précision globale) mais a un rappel `clean` limité.\n"
        "- Les erreurs restantes sont majoritairement des confusions entre sous-types de bugs proches "
        "(`name_error`/`logic_bug`, `index_key_error`/`type_error`), ce qui est cohérent avec des "
        "mutations syntaxiquement valides et sémantiquement subtiles.\n"
    )

    with open(ERROR_ANALYSIS_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"\nAnalyse qualitative sauvegardée : {ERROR_ANALYSIS_PATH}")
    print("\nExemples mal classés sélectionnés (aperçu) :")
    preview = selected[["id", "label", "subtype", "pred_label", "confidence"]].copy()
    preview["confidence"] = preview["confidence"].round(4)
    print(preview.to_string(index=False))


if __name__ == "__main__":
    main()
