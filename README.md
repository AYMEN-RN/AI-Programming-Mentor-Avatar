# AI Programming Mentor Avatar — Backend API

Cette branche ajoute le backend FastAPI de l'étudiant 3 et relie les modules disponibles sur `main` : le détecteur CodeBERT de l'étudiant 1 et le RAG Python de l'étudiant 2.

## Fonctions

- Analyse syntaxique Python toujours disponible, avec ligne et colonne en cas d'erreur.
- Utilisation de CodeBERT lorsque le checkpoint fine-tuné est présent.
- Exécution de tests pytest demandés par l'utilisateur dans un processus séparé avec délai maximal.
- Route mentor qui appelle la recherche documentaire hybride puis Ollama.
- Documentation interactive OpenAPI exposée par FastAPI.

## Endpoints

La capture ci-dessous montre les quatre routes disponibles dans Swagger :

![Liste des endpoints Swagger](captures/endpoints.png)

### `GET /health`

Aucun corps de requête. Retourne l'état de l'API, la disponibilité du checkpoint CodeBERT et un message d'erreur de chargement éventuel.

Exemple de réponse :

```json
{"status":"ok","detector_available":false,"model_error":null,"rag_data_ready":false}
```

### `POST /analyze`

Reçoit `code` (1 à 30 000 caractères), `explain_lines` (booléen, facultatif, défaut `true`) et `top_k` (entier de 1 à 6, défaut `3`). Retourne les diagnostics syntaxiques et, si le modèle est installé, les classes, probabilités et lignes suspectes de CodeBERT. Une erreur de syntaxe est renvoyée directement par l'analyseur Python.

```json
{"code":"def add(a, b):\\n    return a + b","explain_lines":true,"top_k":3}
```

Sans checkpoint, le résultat contient `model_available: false` et l'analyse syntaxique. Les erreurs de validation renvoient HTTP 422.

### `POST /tests/run`

Reçoit `code`, `tests` (pytest, qui importe le module avec `from student_code import ...`) et `timeout_seconds` (1 à 10, défaut `5`). Retourne `status` (`passed`, `failed` ou `timeout`), `passed`, le code retour et les sorties pytest. Les imports sont refusés dans le code étudiant. Les tests peuvent importer `pytest` et `student_code`.

```json
{
  "code":"def add(a, b):\\n    return a + b\\n",
  "tests":"from student_code import add\\n\\ndef test_add():\\n    assert add(2, 3) == 5\\n",
  "timeout_seconds":5
}
```

Le processus séparé, le filtrage syntaxique et le délai borné conviennent aux démonstrations avec de petits exercices de confiance. Ils ne forment pas une frontière de sécurité complète pour du code hostile. Pour une exposition publique ou des soumissions non fiables, exécuter les tests dans un conteneur isolé avec des limites système.

### `POST /mentor`

Reçoit les champs de `/analyze`, plus `question` (facultatif, jusqu'à 2 000 caractères) et `top_k_docs` (1 à 10, défaut `5`). Lance le détecteur, récupère les passages pertinents avec le retriever hybride, puis demande à Ollama de générer une explication avec ses sources. Retourne `detection`, `analysis`, `sources` et `model`. Retourne HTTP 503 si le checkpoint, la base RAG ou Ollama manque.

## Installation et démarrage

Commandes PowerShell depuis la racine du dépôt :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

Pour utiliser le modèle CodeBERT et le RAG, installer aussi les dépendances de leurs modules :

```powershell
python -m pip install -r ml_defect_detector/requirements.txt
python -m pip install -r rag_module/requirements.txt
```

Le checkpoint CodeBERT n'est pas inclus dans Git. Place-le dans `ml_defect_detector/models/codebert_python`, ou définis son chemin avant le démarrage :

```powershell
$env:MENTOR_MODEL_DIR = "C:\chemin\vers\codebert_python"
```

Démarrer l'API :

```powershell
python -m uvicorn backend.main:app --reload
```

Ouvrir `http://127.0.0.1:8000/docs` pour explorer et appeler les endpoints. L'API démarre sans checkpoint afin de laisser disponible `/health`, `/analyze` syntaxique et `/tests/run`.

## Préparer et démarrer le RAG

Depuis la racine du dépôt, créer les documents et l'index dans cet ordre :

```powershell
python rag_module/ingestion/download_docs.py
python rag_module/ingestion/chunk_docs.py
python rag_module/embeddings/build_vectorstore.py
```

Ces étapes créent successivement les documents bruts, les passages découpés et l’index ChromaDB. Il faut les refaire sur une nouvelle installation, car les fichiers générés ne sont pas suivis par Git. La construction des embeddings peut prendre quelques minutes et télécharger `all-MiniLM-L6-v2` au premier lancement.

Installer puis démarrer Ollama et télécharger le modèle de génération :

```powershell
ollama pull llama3.2:latest
ollama serve
```

Si Ollama est déjà démarré par son application ou un autre terminal, ne relance pas `ollama serve` : l’erreur de port 11434 déjà utilisé indique généralement qu’il écoute déjà. Vérifie avec `ollama list` ou `Invoke-RestMethod http://127.0.0.1:11434/api/tags`.

Garder Ollama et l’API dans deux terminaux séparés. Les données documentaires, l’index ChromaDB et les poids du modèle CodeBERT sont générés localement et ignorés par Git.

## Générer le dataset et entraîner le détecteur

Ces commandes sont nécessaires uniquement si les fichiers correspondants ne sont pas déjà présents dans `ml_defect_detector/data/processed` et `ml_defect_detector/models`. Depuis la racine du dépôt, activer `.venv`, installer les dépendances indiquées plus haut, puis entrer dans le module ML :

```powershell
Set-Location ml_defect_detector
```

Créer les splits d’entraînement, de validation et de test. Le script récupère les sources de code Python ; une connexion Internet est requise :

```powershell
python src/build_dataset.py
```

Entraîner d’abord la baseline TF-IDF (facultatif, utile pour la comparaison), puis CodeBERT :

```powershell
python src/train_baseline.py
python src/train_codebert.py
```

L’entraînement CodeBERT télécharge le modèle de base au premier lancement. Sur CPU, il peut durer environ sept heures. Les métriques et l’historique sont écrits dans `results/`, et le modèle final dans `models/codebert_python/`. Le script actuel recommence l’entraînement lorsqu’il est relancé ; les checkpoints et le modèle restent locaux et ne sont pas inclus dans le dépôt.

Pour produire les matrices, courbes et l’analyse à partir des modèles entraînés :

```powershell
python src/evaluate_model.py
Set-Location ..
```

Les scripts de calibration (`src/calibrate_threshold.py`) sont facultatifs ; ils ne sont pas nécessaires au lancement de l’API.

## Ordre complet sur une nouvelle machine

1. Créer et activer `.venv`, puis installer `backend/requirements.txt`, `ml_defect_detector/requirements.txt` et `rag_module/requirements.txt`.
2. Générer le dataset et entraîner CodeBERT avec les commandes ci-dessus, sauf si le checkpoint a déjà été récupéré séparément.
3. Construire le corpus et l’index RAG avec les trois scripts dans l’ordre indiqué.
4. Installer/démarrer Ollama et récupérer `llama3.2:latest`.
5. Démarrer l’API depuis la racine : `python -m uvicorn backend.main:app --reload`.
6. Ouvrir Swagger à `http://127.0.0.1:8000/docs` et vérifier `/health`, puis essayer `/analyze`, `/tests/run` et `/mentor`.

Pour un démarrage quotidien après préparation, il suffit d’activer `.venv`, de s’assurer qu’Ollama tourne, puis de lancer Uvicorn. Ne relance pas l’entraînement ni la construction RAG si leurs fichiers locaux sont encore présents.

## Tester l'application

### Tests automatisés du backend

Depuis la racine du dépôt avec l'environnement activé :

```powershell
python -m pytest backend/tests -q
```

### Appels HTTP rapides

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health

$body = @{
  code = "def add(a, b):`n    return a + b`n"
  explain_lines = $true
  top_k = 3
} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/analyze -Method Post -ContentType "application/json" -Body $body
```

Pour vérifier `/tests/run` et `/mentor`, utiliser les exemples JSON ci-dessus depuis `/docs`. `/mentor` nécessite le checkpoint, l'index RAG construit et Ollama démarré.

## Organisation du code

```text
backend/
├── main.py          # Application FastAPI et routes HTTP
├── schemas.py       # Validation des requêtes
├── services.py      # Adaptateurs analyse, CodeBERT et RAG
├── test_runner.py   # Lancement borné des tests pytest
└── tests/           # Tests ciblés du backend
```

Les poids CodeBERT et les données RAG restent gérés par leurs modules respectifs. Le backend charge le détecteur une fois au démarrage et importe les dépendances lourdes du RAG uniquement au premier appel de `/mentor`.
