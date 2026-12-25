import inspect
import json
import math
import os
import time

import numpy as np
import pandas as pd
import torch
from datasets import Dataset
from torch.utils.data import DataLoader
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)

SEED = 42
MODEL_NAME = "microsoft/codebert-base"
MAX_LENGTH = 256
DATA_DIR = "data/processed"
OUTPUT_ROOT = "models/codebert_python"
CHECKPOINT_DIR = os.path.join(OUTPUT_ROOT, "checkpoints")
METRICS_PATH = "results/codebert_metrics.json"
HISTORY_PATH = "results/codebert_history.json"

LABELS = {
    0: "clean",
    1: "syntax_error",
    2: "name_error",
    3: "type_error",
    4: "index_key_error",
    5: "logic_bug",
}
ID2LABEL = {i: name for i, name in LABELS.items()}
LABEL2ID = {name: i for i, name in LABELS.items()}
LABEL_NAMES = [LABELS[i] for i in range(len(LABELS))]


def load_split(name: str) -> pd.DataFrame:
    path = os.path.join(DATA_DIR, f"{name}.csv")
    df = pd.read_csv(path, encoding="utf-8")
    required = {"code", "label_id", "label"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes dans {path}: {sorted(missing)}")
    return df


def tokenize_split(df: pd.DataFrame, tokenizer) -> Dataset:
    encodings = tokenizer(
        df["code"].astype(str).tolist(),
        truncation=True,
        max_length=MAX_LENGTH,
        padding=False,
    )
    return Dataset.from_dict({
        "input_ids": encodings["input_ids"],
        "attention_mask": encodings["attention_mask"],
        "labels": df["label_id"].astype(int).tolist(),
    })


def compute_metrics(eval_pred) -> dict:
    if hasattr(eval_pred, "predictions"):
        logits = eval_pred.predictions
        labels = eval_pred.label_ids
    else:
        logits, labels = eval_pred
    if isinstance(logits, tuple):
        logits = logits[0]
    preds = np.argmax(logits, axis=-1)
    return {
        "accuracy": float(accuracy_score(labels, preds)),
        "precision_macro": float(precision_score(labels, preds, average="macro", zero_division=0)),
        "precision_weighted": float(precision_score(labels, preds, average="weighted", zero_division=0)),
        "recall_macro": float(recall_score(labels, preds, average="macro", zero_division=0)),
        "recall_weighted": float(recall_score(labels, preds, average="weighted", zero_division=0)),
        "f1_macro": float(f1_score(labels, preds, average="macro", zero_division=0)),
        "f1_weighted": float(f1_score(labels, preds, average="weighted", zero_division=0)),
    }


def full_metrics(y_true, y_pred) -> dict:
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


def predict_dataset(model, tokenizer, df: pd.DataFrame, device: torch.device, batch_size: int = 8) -> np.ndarray:
    """Inférence fiable en batch (évite les aléas de Trainer.predict après rechargement)."""
    encodings = tokenizer(
        df["code"].astype(str).tolist(),
        truncation=True,
        max_length=MAX_LENGTH,
        padding=False,
    )
    ds = Dataset.from_dict({
        "input_ids": encodings["input_ids"],
        "attention_mask": encodings["attention_mask"],
        "labels": df["label_id"].astype(int).tolist(),
    })
    collator = DataCollatorWithPadding(tokenizer=tokenizer)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, collate_fn=collator)
    model.eval()
    all_logits = []
    with torch.no_grad():
        for batch in loader:
            batch.pop("labels", None)
            batch = {k: v.to(device) for k, v in batch.items()}
            if device.type == "cuda":
                with torch.autocast("cuda", dtype=torch.float16):
                    logits = model(**batch).logits
            else:
                logits = model(**batch).logits
            all_logits.append(logits.float().cpu().numpy())
    return np.concatenate(all_logits, axis=0)


def build_training_args(
    per_device_train_batch_size: int,
    gradient_accumulation_steps: int,
    n_train: int,
    use_fp16: bool,
) -> TrainingArguments:
    sig = inspect.signature(TrainingArguments.__init__).parameters
    eval_key = "eval_strategy" if "eval_strategy" in sig else "evaluation_strategy"

    kwargs = {
        "output_dir": CHECKPOINT_DIR,
        eval_key: "epoch",
        "save_strategy": "epoch",
        "logging_strategy": "epoch",
        "logging_first_step": False,
        "per_device_train_batch_size": per_device_train_batch_size,
        "gradient_accumulation_steps": gradient_accumulation_steps,
        "per_device_eval_batch_size": 8,
        "num_train_epochs": 5,
        "learning_rate": 2e-5,
        "weight_decay": 0.01,
        "fp16": use_fp16,
        "fp16_full_eval": use_fp16,
        # Pic VRAM mesuré batch=8 / max_length=256 / fp16 : ~2.4 Go (< 3.2 Go),
        # donc le gradient checkpointing n'est pas nécessaire (il ralentit fortement).
        "gradient_checkpointing": False,
        "dataloader_num_workers": 0,
        "load_best_model_at_end": True,
        "metric_for_best_model": "f1_macro",
        "greater_is_better": True,
        "save_total_limit": 2,
        "seed": SEED,
        "data_seed": SEED,
        "report_to": "none",
    }

    # Regroupement par longueurs pour réduire le padding dynamique (compat transformers 5)
    if "train_sampling_strategy" in sig:
        kwargs["train_sampling_strategy"] = "group_by_length"

    if "warmup_ratio" in sig:
        kwargs["warmup_ratio"] = 0.1
    else:
        # Compatibilité transformers 5.x (warmup_ratio retiré au profit de warmup_steps)
        steps_per_epoch = math.ceil(
            n_train / (per_device_train_batch_size * gradient_accumulation_steps)
        )
        total_steps = steps_per_epoch * 5
        kwargs["warmup_steps"] = int(0.1 * total_steps)

    return TrainingArguments(**kwargs)


def extract_epoch_history(log_history: list[dict]) -> list[dict]:
    by_epoch: dict[int, dict] = {}
    for record in log_history:
        epoch = record.get("epoch")
        if epoch is None:
            continue
        key = int(round(float(epoch)))
        entry = by_epoch.setdefault(key, {"epoch": key})
        if "loss" in record:
            entry["train_loss"] = float(record["loss"])
        if "train_loss" in record:
            entry["train_loss"] = float(record["train_loss"])
        if "eval_loss" in record:
            entry["eval_loss"] = float(record["eval_loss"])
        if "eval_f1_macro" in record:
            entry["eval_f1_macro"] = float(record["eval_f1_macro"])
        if "eval_accuracy" in record:
            entry["eval_accuracy"] = float(record["eval_accuracy"])
    history = [by_epoch[e] for e in sorted(by_epoch)]
    # Ne garder que les époques évaluées et compléter train_loss si log séparé
    evaluated = [h for h in history if "eval_loss" in h]
    last_train_loss = None
    for h in evaluated:
        if "train_loss" in h:
            last_train_loss = h["train_loss"]
        elif last_train_loss is not None:
            h["train_loss"] = last_train_loss
    return evaluated


def main() -> None:
    os.makedirs(OUTPUT_ROOT, exist_ok=True)
    os.makedirs("results", exist_ok=True)
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

    use_cuda = torch.cuda.is_available()
    use_fp16 = use_cuda
    if use_cuda:
        print(
            f"CUDA actif : {torch.cuda.get_device_name(0)} "
            f"({torch.cuda.get_device_properties(0).total_memory / 1024 ** 3:.2f} GB VRAM)"
        )
    else:
        print("[Avertissement] CUDA indisponible, entraînement sur CPU.")

    train_df = load_split("train")
    val_df = load_split("val")
    test_df = load_split("test")
    print(f"Chargement terminé -> train={len(train_df)}, val={len(val_df)}, test={len(test_df)}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    train_ds = tokenize_split(train_df, tokenizer)
    val_ds = tokenize_split(val_df, tokenizer)
    test_ds = tokenize_split(test_df, tokenizer)
    print(
        f"Tokenisation terminée (max_length={MAX_LENGTH}) -> "
        f"train={len(train_ds)}, val={len(val_ds)}, test={len(test_ds)}"
    )

    data_collator = DataCollatorWithPadding(tokenizer=tokenizer)

    # GTX 1650 4 Go : démarrage à batch 8 + accumulation 4 (effectif 32),
    # avec repli automatique vers batch 4 (effectif 16) puis batch 2 si OOM.
    attempts = [
        {"per_device_train_batch_size": 8, "gradient_accumulation_steps": 4},
        {"per_device_train_batch_size": 4, "gradient_accumulation_steps": 4},
        {"per_device_train_batch_size": 2, "gradient_accumulation_steps": 8},
    ]

    trainer = None
    last_error = None
    for attempt_idx, attempt in enumerate(attempts):
        if attempt_idx > 0:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.reset_peak_memory_stats()
            print(
                f"[Repli OOM] Nouvel essai avec "
                f"batch={attempt['per_device_train_batch_size']}, "
                f"grad_accum={attempt['gradient_accumulation_steps']}"
            )
        print(
            f"\nChargement du modèle {MODEL_NAME} "
            f"(batch={attempt['per_device_train_batch_size']}, grad_accum={attempt['gradient_accumulation_steps']})..."
        )
        model_kwargs = {
            "num_labels": len(LABELS),
            "id2label": ID2LABEL,
            "label2id": LABEL2ID,
            # Prefer the non-pickle checkpoint. Recent PyTorch versions reject
            # legacy .bin files with weights_only=True, while safetensors is safe
            # to load and is available for microsoft/codebert-base.
            "use_safetensors": True,
        }
        try:
            model = AutoModelForSequenceClassification.from_pretrained(
                MODEL_NAME, attn_implementation="sdpa", **model_kwargs
            )
        except TypeError:
            model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, **model_kwargs)
        # Nécessaire avec gradient checkpointing (évite les avertissements/caches inutiles)
        model.config.use_cache = False

        training_args = build_training_args(
            per_device_train_batch_size=attempt["per_device_train_batch_size"],
            gradient_accumulation_steps=attempt["gradient_accumulation_steps"],
            n_train=len(train_ds),
            use_fp16=use_fp16,
        )
        try:
            trainer = Trainer(
                model=model,
                args=training_args,
                train_dataset=train_ds,
                eval_dataset=val_ds,
                data_collator=data_collator,
                processing_class=tokenizer,
                compute_metrics=compute_metrics,
                callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
            )
            t0 = time.time()
            trainer.train()
            print(f"Entraînement terminé en {time.time() - t0:.1f}s")
            last_error = None
            break
        except (torch.cuda.OutOfMemoryError, RuntimeError) as e:
            msg = str(e).lower()
            if "out of memory" not in msg or attempt_idx == len(attempts) - 1:
                raise
            last_error = e
            print(f"[OOM] {e}")
            del trainer
            del model
            trainer = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    if trainer is None:
        raise RuntimeError(f"Entraînement impossible : {last_error}")

    if torch.cuda.is_available():
        print(
            f"VRAM pic allouée : {torch.cuda.max_memory_allocated() / 1024 ** 3:.2f} GB ; "
            f"réservée : {torch.cuda.max_memory_reserved() / 1024 ** 3:.2f} GB"
        )

    # Historique par époque
    history = extract_epoch_history(trainer.state.log_history)
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)
    print(f"Historique sauvegardé : {HISTORY_PATH}")
    for h in history:
        print(
            f"  epoch {h.get('epoch')}: train_loss={h.get('train_loss')}, "
            f"eval_loss={h.get('eval_loss')}, eval_f1_macro={h.get('eval_f1_macro')}"
        )

    # Recharger explicitement le meilleur checkpoint en fp32 pour une évaluation/sauvegarde fiables
    device = torch.device("cuda" if use_cuda else "cpu")
    best_ckpt = trainer.state.best_model_checkpoint
    if best_ckpt and os.path.isdir(best_ckpt):
        print(f"Rechargement du meilleur checkpoint : {best_ckpt}")
        best_model = AutoModelForSequenceClassification.from_pretrained(best_ckpt)
    else:
        best_model = trainer.model
    best_model.to(device)
    best_model.eval()

    # Évaluation du meilleur modèle sur val et test
    val_logits = predict_dataset(best_model, tokenizer, val_df, device, batch_size=8)
    val_pred = np.argmax(val_logits, axis=-1)
    val_metrics = full_metrics(val_df["label_id"].astype(int).to_numpy(), val_pred)

    test_logits = predict_dataset(best_model, tokenizer, test_df, device, batch_size=8)
    test_pred = np.argmax(test_logits, axis=-1)
    test_metrics = full_metrics(test_df["label_id"].astype(int).to_numpy(), test_pred)

    # Sauvegarde du meilleur modèle + tokenizer (poids fp32 standards)
    best_model.save_pretrained(OUTPUT_ROOT)
    tokenizer.save_pretrained(OUTPUT_ROOT)

    metrics = {
        "model": MODEL_NAME,
        "max_length": MAX_LENGTH,
        "best_checkpoint": trainer.state.best_model_checkpoint,
        "best_metric": float(trainer.state.best_metric) if trainer.state.best_metric is not None else None,
        "val": val_metrics,
        "test": test_metrics,
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)

    print("\n=== Résultats CODEBERT ===")
    print(f"Meilleur checkpoint : {trainer.state.best_model_checkpoint}")
    for split_name, m in [("VAL", val_metrics), ("TEST", test_metrics)]:
        print(f"\n{split_name}:")
        print(f"  Accuracy            : {m['accuracy']:.4f}")
        print(f"  Precision (macro)   : {m['precision_macro']:.4f}")
        print(f"  Precision (weighted): {m['precision_weighted']:.4f}")
        print(f"  Recall (macro)      : {m['recall_macro']:.4f}")
        print(f"  Recall (weighted)   : {m['recall_weighted']:.4f}")
        print(f"  F1 (macro)          : {m['f1_macro']:.4f}")
        print(f"  F1 (weighted)       : {m['f1_weighted']:.4f}")

    print("\nClassification report TEST:")
    print(
        classification_report(
            test_df["label_id"].astype(int).to_numpy(),
            test_pred,
            labels=list(LABELS.keys()),
            target_names=LABEL_NAMES,
            digits=4,
            zero_division=0,
        )
    )
    print(f"Modèle et tokenizer sauvegardés : {OUTPUT_ROOT}")
    print(f"Métriques sauvegardées : {METRICS_PATH}")


if __name__ == "__main__":
    main()
