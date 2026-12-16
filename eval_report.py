"""Honest evaluation: train/test overlap, held-out policy agreement, and
cross-validated model accuracy with confidence intervals.

evaluate.py reports exact policy-label agreement on data/scenario_challenge.json.
That number is optimistic: many of those cases reuse training wording verbatim,
so it measures recall of memorised phrasing as much as generalisation. This
script separates the two, scores an independently worded held-out set, and
attaches an interval to every figure so none of them reads as more precise than
152 training examples can support.

Run: python eval_report.py
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score

from intent_model import CONTEXT, INTENT, analyze

ROOT = Path(__file__).resolve().parent
LEVELS = ("STOP & VERIFY", "REVIEW REQUIRED", "NO MISMATCH FOUND")
SETS = {
    "challenge": "data/scenario_challenge.json",
    "holdout": "data/scenario_holdout.json",
    "hindi probe": "data/scenario_hindi_probe.json",
}


def canonical(text: str) -> str:
    """Normalise a sentence for overlap comparison only."""
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"[\s।.,;:!?]+", " ", text).strip()


def overlap(cases: list[dict]) -> tuple[int, list[str]]:
    """Count cases reusing a training sentence verbatim."""
    train = {canonical(t) for group in (INTENT, CONTEXT) for items in group.values() for t in items}
    hits = [c["id"] for c in cases
            if canonical(c["intent"]) in train or (c["context"] and canonical(c["context"]) in train)]
    return len(hits), hits


def score(cases: list[dict]) -> tuple[int, dict, list[tuple[str, str, str]], dict]:
    matrix: dict[str, Counter] = defaultdict(Counter)
    per_slice: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    errors = []
    for case in cases:
        actual = analyze(
            case["intent"], case["context"], case["operation"], case["amount"],
            case.get("recipient", ""), case.get("expected", ""),
        )["level"]
        expected = case["expected_level"]
        matrix[expected][actual] += 1
        bucket = per_slice[case.get("slice", "unspecified")]
        bucket[1] += 1
        if expected == actual:
            bucket[0] += 1
        else:
            errors.append((case["id"], expected, actual))
    return sum(matrix[l][l] for l in LEVELS), matrix, errors, per_slice


def wilson(correct: int, total: int) -> tuple[float, float]:
    """95% Wilson interval — honest about small n in a way k/n is not."""
    if not total:
        return (0.0, 0.0)
    p, z = correct / total, 1.959963985
    d = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / d
    half = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def report_set(name: str, path: Path) -> None:
    cases = json.loads(path.read_text(encoding="utf-8"))
    n_overlap, hits = overlap(cases)
    correct, matrix, errors, per_slice = score(cases)
    lo, hi = wilson(correct, len(cases))

    print(f"\n{name.upper()} SET  ({path.as_posix()}, n={len(cases)})")
    print("-" * 72)
    print(f"  verbatim training overlap : {n_overlap}/{len(cases)} cases ({100*n_overlap/len(cases):.0f}%)")
    if hits:
        print(f"                              {', '.join(hits)}")
    print(f"  exact policy agreement    : {correct}/{len(cases)} = {correct/len(cases):.1%}"
          f"   95% CI [{lo:.0%}, {hi:.0%}]")
    print("  confusion (rows expected, cols predicted; STOP / REVIEW / NO MISMATCH):")
    for label in LEVELS:
        print(f"    {label:18s}", *(f"{matrix[label][p]:3d}" for p in LEVELS))
    print("  by slice:")
    for slice_name, (ok, total) in sorted(per_slice.items()):
        print(f"    {slice_name:14s} {ok}/{total}")
    if errors:
        print("  disagreements:")
        for case_id, expected, actual in errors:
            print(f"    - {case_id}: expected {expected}; got {actual}")


def report_models() -> None:
    print("\nMODEL ACCURACY (repeated 5-fold CV, 10 repeats)")
    print("-" * 72)
    print("  Training accuracy is 1.000 for both tasks: 4,700 features from 96 examples")
    print("  separate the training set perfectly. Only the cross-validated figure means")
    print("  anything, and its interval is wide because the dataset is small.")
    splitter = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)
    for name, groups, chance in (("intent", INTENT, 1 / 3), ("context", CONTEXT, 1 / 2)):
        x = [t for items in groups.values() for t in items]
        y = [label for label, items in groups.items() for _ in items]
        scores = cross_val_score(_pipeline(), x, y, cv=splitter, n_jobs=1)
        lo, hi = np.percentile(scores, [2.5, 97.5])
        print(f"  {name:8s} n={len(x):3d}  CV={scores.mean():.3f}  95% of folds in [{lo:.2f}, {hi:.2f}]"
              f"   (chance {chance:.2f})")


def _pipeline():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline
    return Pipeline([
        ("features", FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char", ngram_range=(2, 5), sublinear_tf=True)),
        ])),
        ("classifier", LogisticRegression(C=8, max_iter=1000, random_state=17)),
    ])


def main() -> int:
    print("PayRakshak AI — evaluation report")
    print("Synthetic, hand-authored data. Not an estimate of real-world fraud detection.")
    for name, relative in SETS.items():
        path = ROOT / relative
        if path.exists():
            report_set(name, path)
        else:
            print(f"\n{name.upper()} SET: {relative} not found; skipped.")
    report_models()
    print("\nRead these together: the challenge figure is inflated by verbatim overlap,")
    print("the held-out figure is the honest one, and both rest on fewer than 30 cases.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
