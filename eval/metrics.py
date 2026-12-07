from __future__ import annotations

import math
from typing import Any


def exact_match(actual: dict[str, Any], expected: dict[str, Any]) -> float:
    return 1.0 if actual == expected else 0.0


def field_accuracy(actual: dict[str, Any], expected: dict[str, Any]) -> float:
    if not expected:
        return 1.0
    hits = sum(1 for key, value in expected.items() if actual.get(key) == value)
    return hits / len(expected)


def list_overlap(actual: list[Any] | None, expected: list[Any] | None) -> float:
    if not expected:
        return 1.0
    actual_set = {str(v).lower() for v in (actual or [])}
    expected_set = {str(v).lower() for v in expected}
    if not actual_set and not expected_set:
        return 1.0
    return len(actual_set & expected_set) / len(actual_set | expected_set)


def rubric_score(actual: dict[str, Any], expected: dict[str, Any]) -> float:
    if not actual:
        return 0.0
    fields = ("incident_id", "executive_summary", "root_cause", "owner", "confidence")
    scores = []
    for field in fields:
        if field not in expected:
            continue
        if field in {"executive_summary", "root_cause"}:
            actual_text = str(actual.get(field, "")).lower()
            expected_text = str(expected[field]).lower()
            overlap = set(actual_text.split()) & set(expected_text.split())
            union = set(actual_text.split()) | set(expected_text.split())
            scores.append(len(overlap) / len(union) if union else 0.0)
        elif field == "confidence":
            scores.append(1.0 - min(1.0, abs(float(actual.get(field, 1)) - float(expected[field]))))
        else:
            scores.append(1.0 if actual.get(field) == expected[field] else 0.0)
    for field in ("contributing_factors", "remediation_actions"):
        if field in expected:
            scores.append(list_overlap(actual.get(field), expected[field]))
    return sum(scores) / len(scores) if scores else 0.0


def macro_f1(records: list[tuple[str, str]]) -> float:
    labels = sorted({label for _, label in records} | {label for label, _ in records})
    f1s = []
    for label in labels:
        tp = sum(1 for actual, expected in records if actual == label and expected == label)
        fp = sum(1 for actual, expected in records if actual == label and expected != label)
        fn = sum(1 for actual, expected in records if actual != label and expected == label)
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
        f1s.append(f1)
    return sum(f1s) / len(f1s) if f1s else 0.0
