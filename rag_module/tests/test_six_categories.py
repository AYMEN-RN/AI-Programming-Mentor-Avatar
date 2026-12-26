from retrieval.hybrid_retriever import retrieve_for_detection
from generation.llm_generator import generate_answer
import json


TEST_CASES = [
    {
        "name": "syntax_error",
        "code": """
def calculate_total(price, tax)
    return price + tax
""",
        "label": "syntax_error",
        "suspected_lines": [2],
        "question": "Explique le problème dans ce code."
    },
    {
        "name": "name_error",
        "code": """
def calculate_total(price):
    return price + tax
""",
        "label": "name_error",
        "suspected_lines": [3],
        "question": "Pourquoi cette fonction ne fonctionne-t-elle pas ?"
    },
    {
        "name": "type_error",
        "code": """
def display_age(age):
    return "Age: " + age

print(display_age(25))
""",
        "label": "type_error",
        "suspected_lines": [2],
        "question": "Explique l'erreur et propose une correction."
    },
    {
        "name": "index_key_error",
        "code": """
numbers = [10, 20, 30]
print(numbers[5])
""",
        "label": "index_key_error",
        "suspected_lines": [2],
        "question": "Pourquoi cet accès à la liste pose-t-il problème ?"
    },
    {
        "name": "logic_bug",
        "code": """
def is_even(number):
    return number % 2 == 1

print(is_even(4))
""",
        "label": "logic_bug",
        "suspected_lines": [2],
        "question": "La fonction donne-t-elle le résultat attendu ?"
    },
    {
        "name": "clean",
        "code": """
def calculate_average(numbers):
    if not numbers:
        return 0

    return sum(numbers) / len(numbers)

print(calculate_average([10, 20, 30]))
""",
        "label": "clean",
        "suspected_lines": [],
        "question": "Analyse ce code et explique son fonctionnement."
    }
]


def create_detection(label, suspected_lines):
    return {
        "has_defect": label != "clean",
        "predicted_label": label,
        "confidence": 0.95,
        "top_predictions": [
            {"label": label, "score": 0.95},
            {"label": "clean" if label != "clean" else "logic_bug",
             "score": 0.03},
            {"label": "logic_bug" if label != "logic_bug" else "name_error",
             "score": 0.02}
        ],
        "probabilities": {},
        "suspected_lines": suspected_lines,
        "truncated": False
    }


for case in TEST_CASES:
    print("\n" + "=" * 70)
    print("TEST:", case["name"])
    print("=" * 70)

    detection = create_detection(
        case["label"],
        case["suspected_lines"]
    )

    retrieved_context = retrieve_for_detection(
        code=case["code"],
        detection=detection
    )

    result = generate_answer(
        code=case["code"],
        detection=detection,
        retrieved_context=retrieved_context,
        question=case["question"]
    )

    print("\nGENERATED ANSWER:\n")
    print(result["analysis"]["answer"])

    print("\nSOURCES:\n")
    print(json.dumps(result["sources"], indent=2, ensure_ascii=False))
