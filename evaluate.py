"""Report policy-level agreement on a small, hand-labelled synthetic challenge set."""
import json
from collections import Counter, defaultdict
from pathlib import Path

from intent_model import analyze

ROOT = Path(__file__).resolve().parent
LEVELS = ("STOP & VERIFY", "REVIEW REQUIRED", "NO MISMATCH FOUND")


def evaluate():
    cases = json.loads((ROOT / "data/scenario_challenge.json").read_text(encoding="utf-8"))
    matrix = defaultdict(Counter)
    errors = []
    for case in cases:
        actual = analyze(
            case["intent"], case["context"], case["operation"], case["amount"],
            case.get("recipient", ""), case.get("expected", ""),
        )
        expected = case["expected_level"]
        level = actual["level"]
        matrix[expected][level] += 1
        if expected != level:
            errors.append((case["id"], expected, level))
    correct = sum(matrix[label][label] for label in LEVELS)
    print(f"Exact policy-label agreement: {correct}/{len(cases)} (synthetic challenge set)")
    print("Rows: expected. Columns: predicted in STOP / REVIEW / NO MISMATCH order.")
    for label in LEVELS:
        print(f"{label:20s}", *(matrix[label][prediction] for prediction in LEVELS))
    print("Disagreements:")
    for case_id, expected, actual in errors:
        print(f"- {case_id}: expected {expected}; got {actual}")
    print("Not representative of real-world fraud rates or model accuracy.")
    return correct, len(cases)


if __name__ == "__main__":
    evaluate()
