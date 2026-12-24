# Étudiant 1 — Deep Learning et détection des erreurs Python

Ce module fournit le détecteur de défauts Python du projet **AI Programming Mentor Avatar**.
Il entraîne, compare et expose deux approches : une baseline TF-IDF + LogisticRegression et
un modèle **CodeBERT** fine-tuné (`microsoft/codebert-base`) sur 6 classes.

---

## 1. Méthodologie

### Pourquoi un dataset Python plutôt que Devign/C ?

Devign cible la détection de vulnérabilités en C/C++ (code de type sécurité logicielle), alors que
le projet est un mentor d'apprentissage **Python** orienté pédagogie. Utiliser un dataset Python
issu de `google-research-datasets/mbpp`, `openai/openai_humaneval` et
`Nan-Do/code-search-net-python` (streaming, `max_csn=5500`) permet :

- d'aligner le domaine d'entraînement sur les extraits Python envoyés par l'éditeur et le backend ;
- de couvrir les erreurs réellement rencontrées par un étudiant Python (syntaxe, noms, types,
  indices/clés, logique) plutôt que des vulnérabilités C ;
- de disposer de code Python exécutable et lisible, exploitable par le RAG Python de l'Étudiant 2 ;
- de générer des erreurs contrôlées et réalistes par mutation du code source.

### Labels et génération des défauts

Les 6 classes sont :

| id | label | signification |
|---:|---|---|
| 0 | `clean` | code Python valide et fonctionnel |
| 1 | `syntax_error` | code invalide à `ast.parse()` |
| 2 | `name_error` | variable/fonction/builtin mal orthographié ou non défini |
| 3 | `type_error` | opération/type incompatible |
| 4 | `index_key_error` | index hors bornes, clé absente, liste vide indexée |
| 5 | `logic_bug` | comparaison/accumulation/retour/opérateur incorrect |

Les mutations sont générées par `src/build_dataset.py` :
- `syntax_error` doit échouer à `ast.parse()` (colon manquant, `=` dans une condition,
  parenthèse non fermée, indentation erronée) ;
- `name_error`, `type_error`, `index_key_error`, `logic_bug` doivent passer `ast.parse()`
  et différer du code source ;
- `mutate_index_key_error` renforce les cas `range(len(x)+1)`, `arr[0]`/`arr[-1]` →
  `arr[len(arr)]`, `arr[var]` → `arr[var+1]`, `while i <= len(...)`, `d.get()` → `d[...]`,
  clé absente, accès `[0]` après `= []` ;
- `mutate_type_error` couvre `for x in range(n)` → `for x in n`, suppression de `str(...)`,
  `len(int(...))`, `range(str(...))`, concaténations incompatibles.

### Split anti-fuite

1. Collecte de **6347 fonctions Python saines et uniques**.
2. Split des fonctions sources **avant toute mutation** : **70 % train / 15 % val / 15 % test**
   (`train=4442`, `val=952`, `test=953`).
3. Déduplication exacte des `code` entre splits et vérification automatique de l'absence de fuite
   de `code` et de `func_id` (hash SHA-1 de la source).
4. Équilibrage par classe : **train=3900** (650/classe), **val=840** (140/classe),
   **test=840** (140/classe).

---

## 2. Résultats de comparaison Baseline vs CodeBERT

### Hyperparamètres CodeBERT

- `microsoft/codebert-base`, 6 classes (`id2label` / `label2id` configurés)
- `max_length=256`, `fp16=True`, `dataloader_num_workers=0`
- `per_device_train_batch_size=8`, `gradient_accumulation_steps=4` (batch effectif 32)
- `learning_rate=2e-5`, `weight_decay=0.01`, warmup 10 %, 5 époques
- `EarlyStoppingCallback(patience=2)`, sélection sur `eval_f1_macro`
- Pic VRAM observé : **2,92 Go** (< 3,2 Go) ; gradient checkpointing non nécessaire
- Meilleur checkpoint : `models/codebert_python/checkpoints/checkpoint-610`

### Métriques globales sur `test.csv` (840 exemples)

| Métrique | Baseline TF-IDF + LogReg | CodeBERT | Gain |
|---|---:|---:|---:|
| Accuracy | 0.5440 | **0.6714** | +0.1274 |
| Precision macro | 0.5411 | **0.7014** | +0.1603 |
| Precision weighted | 0.5411 | **0.7014** | +0.1603 |
| Recall macro | 0.5440 | **0.6714** | +0.1274 |
| Recall weighted | 0.5440 | **0.6714** | +0.1274 |
| F1 macro | 0.5327 | **0.6780** | +0.1453 |
| F1 weighted | 0.5327 | **0.6780** | +0.1453 |

### F1-score par classe sur `test.csv`

| Classe | Baseline | CodeBERT |
|---|---:|---:|
| clean | 0.2353 | 0.3788 |
| syntax_error | 0.5742 | 0.8923 |
| name_error | 0.4735 | 0.6006 |
| type_error | 0.8093 | 0.7967 |
| index_key_error | 0.6646 | 0.7681 |
| logic_bug | 0.4390 | 0.6316 |

### Évaluation binaire `clean` vs `defective`

Mapping : `clean` (label 0) vs `defective` (labels 1 à 5 réunis).

| Modèle | Accuracy | Precision | Recall | F1 | Clean recall | Defective recall |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 0.7988 | 0.8498 | 0.9214 | 0.8842 | 0.1857 | 0.9214 |
| CodeBERT | 0.8048 | 0.8743 | 0.8943 | 0.8842 | 0.3571 | 0.8943 |

Matrice binaire CodeBERT :
- `TN = 50` (clean → clean), `FP = 90` (clean → defective)
- `FN = 74` (defective → clean), `TP = 626` (defective → defective)

### Calibration testée (`src/calibrate_threshold.py`)

Un facteur multiplicatif sur `P(clean)` a été recherché sur `val.csv` :
- base (`factor=1.0`) : val F1 macro = 0.6624, rappel bugs = 0.9014
- meilleur facteur `1.3` : val F1 macro = 0.6710, mais rappel bugs = 0.8414 (**dégradation**)
- sur test : F1 macro = 0.6780 → 0.6752 avec `1.3`, accuracy 0.6714 → 0.6583

La calibration **n'est donc pas appliquée par défaut** dans `detector.py`
(`apply_to_detector=false` dans `results/calibration_eval.json`) afin de ne pas dégrader le
rappel des bugs.

### Limites identifiées

- La classe `clean` reste la plus difficile : rappel 0,3571 et F1 0,3788 ; confusion dominante
  `clean → name_error` (45 cas) puis `clean → logic_bug` (32 cas).
- Le modèle confond aussi des sous-types proches (`type_error → name_error`,
  `index_key_error → logic_bug`, `logic_bug → clean`).
- Entrées tronquées à 256 tokens (`truncated=true` dans la sortie) : les fonctions très longues
  perdent du contexte.
- Les mutations synthétiques peuvent créer des artefacts de style ; un entraînement sur des
  erreurs réelles d'étudiants serait un complément utile.
- L'explication par occlusion de lignes est une heuristique purement Deep Learning : elle
  identifie les lignes dont le masquage fait chuter la probabilité du défaut, sans garantie
  sémantique formelle.
- Évaluation limitée à un seul GPU (GTX 1650 4 Go) et à un seul seed.

---

## 3. Guide d'intégration — Étudiants 2 (RAG) et 3 (Backend FastAPI)

### Installation / import

Depuis la racine `ml_defect_detector/` (avec le virtualenv actif) :

```bash
pip install -r requirements.txt
```

Import Python :

```python
from src.detector import CodeDefectDetector

detector = CodeDefectDetector(
    model_dir="models/codebert_python",
    device=None,        # "cuda" si dispo, sinon "cpu" ; forcer "cpu" possible
    max_length=256,
)

result = detector.predict(
    code='def get_last(arr):\n    return arr[len(arr)]\n',
    explain_lines=True,
    top_k=3,
)
```

Le modèle et le tokenizer sont chargés **une seule fois** dans `__init__` : instanciez le
détecteur au démarrage de l'API (FastAPI startup/lifespan) et réutilisez l'objet, pas à chaque
requête. L'inférence est faite sous `torch.no_grad()` et le résultat est directement
JSON-sérialisable.

### Contrat JSON exact de `predict()`

```json
{
  "has_defect": true,
  "predicted_label": "index_key_error",
  "confidence": 0.9625,
  "top_predictions": [
    {"label": "index_key_error", "score": 0.9625162482261658},
    {"label": "clean", "score": 0.011809639632701874},
    {"label": "logic_bug", "score": 0.010876894928514957}
  ],
  "probabilities": {
    "clean": 0.011809639632701874,
    "syntax_error": 0.003995528910309076,
    "name_error": 0.004207773599773645,
    "type_error": 0.006593949161469936,
    "index_key_error": 0.9625162482261658,
    "logic_bug": 0.010876894928514957
  },
  "suspected_lines": [2],
  "truncated": false,
  "model_name": "microsoft/codebert-base",
  "device": "cuda"
}
```

Champs :

| Champ | Type | Description |
|---|---|---|
| `has_defect` | `bool` | `True` si `predicted_label != "clean"` |
| `predicted_label` | `str` | label prédit parmi les 6 classes |
| `confidence` | `float` | probabilité de la classe prédite, arrondie à 4 décimales |
| `top_predictions` | `list[dict]` | `top_k` classes : `{"label": str, "score": float}`, triées décroissant |
| `probabilities` | `dict[str, float]` | softmax sur les 6 classes (somme ≈ 1.0) |
| `suspected_lines` | `list[int]` | lignes 1-indexées fautives probables ; `[]` si `clean` ou `explain_lines=False` |
| `truncated` | `bool` | `True` si le code dépasse `max_length` tokens |
| `model_name` | `str` | toujours `"microsoft/codebert-base"` |
| `device` | `str` | `"cuda"` ou `"cpu"` |

Erreurs : `code` vide, espaces uniquement ou non-chaîne → `ValueError`.

### Exemple d'intégration FastAPI (Étudiant 3)

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.detector import CodeDefectDetector

app = FastAPI()
detector = CodeDefectDetector()  # chargé une fois au démarrage

class CodeRequest(BaseModel):
    code: str
    explain_lines: bool = True

@app.post("/analyze")
def analyze(req: CodeRequest):
    try:
        return detector.predict(req.code, explain_lines=req.explain_lines)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
```

`results/error_analysis.md` et les matrices de confusion dans `results/` fournissent les
statistiques et exemples d'erreurs utiles pour la documentation et les tests d'intégration.

### Signification pédagogique des 6 labels pour le RAG (Étudiant 2)

Le RAG doit utiliser `predicted_label` comme filtre/requête sur des fiches de cours et exercices
Python, et `suspected_lines` pour cibler l'explication dans l'éditeur.

| Label | Signification pédagogique | Concepts / requêtes RAG recommandées |
|---|---|---|
| `clean` | Code valide, aucune erreur détectée | Bonnes pratiques Python, feedback positif, tests unitaires |
| `syntax_error` | Le code ne se parse pas (`SyntaxError`/`IndentationError`) | Deux-points après `def/if/for/while`, `==` vs `=`, parenthèses fermées, indentation cohérente |
| `name_error` | Utilisation d'un nom inexistant ou mal orthographié (`NameError`) | Portée des variables, variables non initialisées, fautes de frappe, fonctions/builtins (`len`, `range`) |
| `type_error` | Opération entre types incompatibles (`TypeError`) | Types Python (`int`, `str`, `list`), conversions `int()`/`str()`, concaténation, itération sur un entier, `range()` |
| `index_key_error` | Accès liste/dict invalide (`IndexError`/`KeyError`) | Indices 0-indexés, bornes `len()`, `[-1]`, listes vides, méthodes `dict.get()`, clés de dictionnaire |
| `logic_bug` | Le code s'exécute mais le résultat est faux | Opérateurs de comparaison, accumulation `+=`, retour prématuré dans une boucle, division entière `//`, conditions |

Pour l'Étudiant 4 (avatar / éditeur), `suspected_lines` est directement exploitable pour
surligner les lignes 1-indexées dans l'éditeur, et `truncated` signale qu'un extrait trop long
a été tronqué à 256 tokens.

---

## 4. Fichiers principaux

- `src/build_dataset.py` — construction et contrôle anti-fuite du dataset
- `src/train_baseline.py` — baseline TF-IDF + LogisticRegression
- `src/train_codebert.py` — fine-tuning CodeBERT
- `src/evaluate_model.py` — rapports, matrices, courbes, analyse d'erreurs
- `src/detector.py` — module d'inférence `CodeDefectDetector`
- `src/calibrate_threshold.py` — évaluation de la calibration de `P(clean)`
- `tests/test_detector.py` — tests pytest du détecteur
- `results/` — métriques JSON, matrices de confusion PNG 300 dpi, courbes, `error_analysis.md`
- `models/baseline/`, `models/codebert_python/` — modèles sauvegardés
