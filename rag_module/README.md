
# RAG Module – AI Programming Mentor Avatar

## 1. Présentation

Ce module fournit un assistant pédagogique Python basé sur le RAG (Retrieval-Augmented Generation).

Il récupère des passages pertinents de la documentation officielle Python à partir du code soumis, du résultat de détection et de la question de l'utilisateur. Ces passages sont ensuite transmis à un LLM pour générer une explication contextualisée, accompagnée de sources documentaires.

Le module ne détecte pas lui-même les erreurs : il exploite le résultat fourni par le module de détection.

## 2. Structure du module

```text
rag_module/
├── embeddings/
│   └── build_vectorstore.py
├── generation/
│   ├── __init__.py
│   ├── llm_generator.py
│   └── prompts.py
├── ingestion/
│   ├── download_docs.py
│   ├── chunk_docs.py
│   └── inspect_docs.py
├── retrieval/
│   └── hybrid_retriever.py
├── tests/
│   ├── test_hybrid_retrieval.py
│   ├── test_mentor_integration.py
│   └── test_six_categories.py
├── requirements.txt
└── README.md
```

### Responsabilités des dossiers

| Dossier | Responsabilité |
|---|---|
| `ingestion/` | Téléchargement et préparation de la documentation Python. |
| `embeddings/` | Génération des embeddings et construction de la base vectorielle. |
| `retrieval/` | Recherche hybride des passages documentaires pertinents. |
| `generation/` | Construction des prompts et génération des explications avec le LLM. |
| `tests/` | Vérification de la recherche et de l'intégration du module. |

Les répertoires `data/` et `vectorstore/` sont générés localement pendant l'exécution. Ils contiennent respectivement les documents préparés et la base ChromaDB.

## 3. Pipeline de fonctionnement

Le traitement suit les étapes suivantes :

1. **Ingestion** : téléchargement de neuf pages de la documentation officielle Python.
2. **Chunking** : nettoyage et découpage des documents en blocs de 1 000 caractères, avec un chevauchement de 200 caractères.
3. **Embeddings** : transformation des chunks en vecteurs avec `all-MiniLM-L6-v2`.
4. **Indexation** : stockage des vecteurs dans ChromaDB.
5. **Retrieval** : recherche lexicale BM25 et recherche sémantique ChromaDB.
6. **Fusion** : combinaison des résultats avec Reciprocal Rank Fusion (RRF).
7. **Generation** : transmission des passages récupérés au modèle Llama 3.2 via Ollama.
8. **Response** : retour d'une explication pédagogique et des sources documentaires associées.

## 4. Principaux composants

### Ingestion

**`download_docs.py`**

Télécharge les pages de documentation Python configurées et extrait leur contenu.

**`chunk_docs.py`**

Nettoie et découpe les documents en chunks. Les métadonnées des sources sont conservées.

**`inspect_docs.py`**

Permet d'inspecter les documents préparés. C'est un utilitaire de vérification, pas une étape obligatoire du pipeline.

### Embeddings

**`build_vectorstore.py`**

- Charge les chunks préparés.
- Génère leurs embeddings.
- Construit la collection ChromaDB `python_documentation`.

### Retrieval

**`hybrid_retriever.py`**

Deux fonctions principales :

- `retrieve_hybrid(question, top_k=5, candidate_k=20)` : effectue la recherche lexicale et sémantique, puis fusionne les résultats avec RRF.
- `retrieve_for_detection(code, detection, question=None, top_k=5, candidate_k=20)` : enrichit la recherche à partir du code, du résultat de détection et de la question de l'utilisateur.

Les catégories de détection prises en charge sont :

- `clean`
- `syntax_error`
- `name_error`
- `type_error`
- `index_key_error`
- `logic_bug`

### Generation

**`prompts.py`**

Contient les instructions pédagogiques du mentor et la construction du prompt transmis au LLM.

**`llm_generator.py`**

La fonction `generate_answer(code, detection, retrieved_context, question=None)` :

- prépare le contexte documentaire ;
- construit les messages destinés au LLM ;
- appelle Llama 3.2 via Ollama ;
- retourne une réponse structurée avec les informations de détection, l'explication et les sources associées.

## 5. Entrées et sorties

### Entrées

Le module de génération reçoit :

| Paramètre | Type | Description |
|---|---|---|
| `code` | `str` | Code Python soumis par l'utilisateur. |
| `detection` | `dict` | Résultat fourni par le module de détection. |
| `retrieved_context` | `dict` | Résultat de la recherche documentaire hybride. |
| `question` | `str` ou `None` | Question facultative de l'utilisateur. |

Le résultat de détection peut notamment contenir le label prédit, le niveau de confiance et les lignes suspectes.

### Sortie

`generate_answer()` retourne un dictionnaire de la forme :

```python
{
    "detection": {
        "has_defect": True,
        "predicted_label": "index_key_error",
        "confidence": 0.96,
        "top_predictions": [],
        "probabilities": {},
        "suspected_lines": [2],
        "truncated": False
    },
    "analysis": {
        "answer": "Explication pédagogique au format Markdown..."
    },
    "sources": [],
    "model": "llama3.2:latest"
}
```

Les valeurs ci-dessus illustrent la structure de sortie ; elles ne constituent pas des valeurs fixes.

La réponse est organisée autour de l'identification du problème, de son explication, d'une correction suggérée et des raisons pour lesquelles cette correction fonctionne.

## 6. Technologies et configuration

| Élément | Technologie |
|---|---|
| Langage | Python |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Base vectorielle | ChromaDB |
| Recherche lexicale | BM25 (`rank-bm25`) |
| Fusion des résultats | Reciprocal Rank Fusion (RRF) |
| LLM | Llama 3.2 |
| Exécution du LLM | Ollama |

### Paramètres principaux

- Taille des chunks : `1000` caractères.
- Overlap : `200` caractères.
- Collection ChromaDB : `python_documentation`.
- Constante RRF : `60`.
- Nombre de résultats retournés par défaut : `5`.
- Nombre de candidats récupérés par recherche : `20`.

Le modèle d'embedding est téléchargé automatiquement depuis Hugging Face lors de son premier chargement.

Aucune clé API n'est nécessaire pour utiliser Ollama en local. La variable `HF_TOKEN` est facultative et peut être utilisée pour l'authentification Hugging Face.

## 7. Installation et exécution

Toutes les commandes suivantes sont à exécuter depuis le dossier `rag_module/`.

### 7.1. Créer l'environnement virtuel

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 7.2. Installer les dépendances

```powershell
pip install -r requirements.txt
```

Si certaines dépendances utilisées directement par les scripts ne sont pas présentes dans `requirements.txt`, installer également :

```powershell
pip install beautifulsoup4 rank-bm25 ollama
```

### 7.3. Préparer Ollama

Installer Ollama, puis télécharger le modèle :

```powershell
ollama pull llama3.2:latest
ollama list
```

Ollama doit être actif pour exécuter les tests de génération.

### 7.4. Construire la base documentaire

Exécuter les scripts dans cet ordre :

```powershell
python ingestion/download_docs.py
python ingestion/chunk_docs.py
python embeddings/build_vectorstore.py
```

Ces commandes préparent les données et construisent la base vectorielle locale.

### 7.5. Exécuter les tests

**Test de recherche hybride :**

```powershell
python -m tests.test_hybrid_retrieval
```

**Test d'intégration du mentor :**

```powershell
python -m tests.test_mentor_integration
```

**Test des six catégories de détection :**

```powershell
python -m tests.test_six_categories
```

Les tests d'intégration et des catégories utilisent des résultats de détection simulés. Ils vérifient le fonctionnement du RAG et de la génération, mais ne valident pas directement le modèle CodeBERT.

## 8. Données générées localement

Après la préparation, le module utilise notamment :

```text
rag_module/
├── data/
│   ├── raw/
│   └── processed/
└── vectorstore/
    └── chroma_db/
```

- `data/raw/` : documents téléchargés.
- `data/processed/` : documents nettoyés et découpés.
- `vectorstore/chroma_db/` : base vectorielle ChromaDB.

Ces données sont générées localement et doivent être reconstruites avec les commandes de la section 7 si elles ne sont pas disponibles.

---

**Note :** le module RAG est conçu pour être appelé par l'orchestrateur principal. Il reçoit le code et le résultat de détection, récupère le contexte documentaire et retourne une explication pédagogique structurée.
```
