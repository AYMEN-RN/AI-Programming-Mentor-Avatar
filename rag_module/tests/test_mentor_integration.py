from retrieval.hybrid_retriever import retrieve_for_detection
from generation.llm_generator import generate_answer


code = """
numbers = [10, 20, 30, 40, 50]
print(numbers[10])
"""

# Simulation conforme à la sortie de Student 1
detection = {
    "has_defect": True,
    "predicted_label": "index_key_error",
    "confidence": 0.9625,
    "top_predictions": [
        {"label": "index_key_error", "score": 0.9625},
        {"label": "clean", "score": 0.0118},
        {"label": "logic_bug", "score": 0.0108}
    ],
    "probabilities": {
        "clean": 0.0118,
        "syntax_error": 0.0040,
        "name_error": 0.0042,
        "type_error": 0.0066,
        "index_key_error": 0.9625,
        "logic_bug": 0.0108
    },
    "suspected_lines": [2],
    "truncated": False
}

# 1. Recherche documentaire enrichie
retrieved_context = retrieve_for_detection(
    code=code,
    detection=detection
)

print("Retrieved documents:", retrieved_context["retrieved_count"])

# 2. Génération pédagogique
result = generate_answer(
    code=code,
    detection=detection,
    retrieved_context=retrieved_context
)

# 3. Affichage du résultat
import json

print(json.dumps(result, indent=4, ensure_ascii=False))
