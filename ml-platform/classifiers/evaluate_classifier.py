import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

import joblib
from sklearn.metrics import accuracy_score
from sklearn.metrics import confusion_matrix
from sklearn.metrics import precision_recall_fscore_support

from classifiers.dataset import load_training_dataset


DEFAULT_TEST_SIZE = 0.2
DEFAULT_RANDOM_STATE = 42


def split_dataset(
    descriptions: list[str],
    labels: list[str],
    test_size: float = DEFAULT_TEST_SIZE,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> tuple[list[str], list[str], list[str], list[str]]:
    if not 0 < test_size < 1:
        raise ValueError("test_size must be greater than 0 and less than 1.")
    if len(descriptions) != len(labels):
        raise ValueError("Descriptions and labels must have the same length.")

    class_counts = Counter(labels)
    if len(class_counts) < 2:
        raise ValueError("Training requires at least two distinct labels.")

    evaluable_labels = {
        label for label, count in class_counts.items() if count >= 2
    }
    if len(evaluable_labels) < 2:
        raise ValueError(
            "Stratified evaluation requires at least two labels with "
            "two or more examples each."
        )

    evaluable_indices_by_label = {
        label: [
            index
            for index, current_label in enumerate(labels)
            if current_label == label
        ]
        for label in sorted(evaluable_labels)
    }
    train_only_indices = [
        index
        for index, label in enumerate(labels)
        if label not in evaluable_labels
    ]
    evaluable_count = sum(map(len, evaluable_indices_by_label.values()))

    test_count = math.ceil(evaluable_count * test_size)
    if test_count < len(evaluable_labels):
        raise ValueError(
            "The requested test split is too small to represent every "
            "evaluation label."
        )
    if evaluable_count - test_count < len(evaluable_labels):
        raise ValueError(
            "The requested training split is too small to represent "
            "every evaluation label."
        )

    test_counts = {
        label: max(
            1,
            min(
                len(indices) - 1,
                math.floor(len(indices) * test_size),
            ),
        )
        for label, indices in evaluable_indices_by_label.items()
    }
    while sum(test_counts.values()) < test_count:
        candidates = [
            label
            for label, indices in evaluable_indices_by_label.items()
            if test_counts[label] < len(indices) - 1
        ]
        if not candidates:
            raise ValueError("Unable to allocate the requested test split.")
        next_label = max(
            candidates,
            key=lambda label: (
                len(evaluable_indices_by_label[label]) * test_size
                - test_counts[label],
                label,
            ),
        )
        test_counts[next_label] += 1
    while sum(test_counts.values()) > test_count:
        candidates = [
            label for label, count in test_counts.items() if count > 1
        ]
        if not candidates:
            raise ValueError("Unable to allocate the requested test split.")
        next_label = max(
            candidates,
            key=lambda label: (
                test_counts[label]
                - len(evaluable_indices_by_label[label]) * test_size,
                label,
            ),
        )
        test_counts[next_label] -= 1

    generator = random.Random(random_state)
    test_indices = []
    for label, indices in evaluable_indices_by_label.items():
        shuffled_indices = list(indices)
        generator.shuffle(shuffled_indices)
        test_indices.extend(shuffled_indices[: test_counts[label]])

    test_index_set = set(test_indices)
    train_indices = [
        index
        for index, label in enumerate(labels)
        if label in evaluable_labels and index not in test_index_set
    ]
    train_indices.extend(train_only_indices)
    train_indices.sort()
    test_indices.sort()
    train_descriptions = [descriptions[index] for index in train_indices]
    test_descriptions = [descriptions[index] for index in test_indices]
    train_labels = [labels[index] for index in train_indices]
    test_labels = [labels[index] for index in test_indices]
    return train_descriptions, test_descriptions, train_labels, test_labels


def calculate_metrics(
    expected: list[str],
    predicted: list[str],
    labels: list[str],
    all_labels: list[str] | None = None,
) -> dict:
    if len(expected) != len(predicted):
        raise ValueError(
            "Expected and predicted labels must have the same length."
        )
    if not expected:
        raise ValueError("Metrics require at least one test example.")

    precision, recall, f1, support = precision_recall_fscore_support(
        expected,
        predicted,
        labels=labels,
        zero_division=0,
    )
    macro = precision_recall_fscore_support(
        expected,
        predicted,
        labels=labels,
        average="macro",
        zero_division=0,
    )
    weighted = precision_recall_fscore_support(
        expected,
        predicted,
        labels=labels,
        average="weighted",
        zero_division=0,
    )
    model_labels = set(all_labels or labels)
    confusion_labels = sorted(model_labels.union(predicted))
    matrix = confusion_matrix(expected, predicted, labels=confusion_labels)
    unvalidated_labels = sorted(model_labels.difference(labels))
    unvalidated_predictions = Counter(
        label for label in predicted if label in unvalidated_labels
    )

    return {
        "evaluated_labels": labels,
        "unvalidated_labels": unvalidated_labels,
        "unvalidated_prediction_counts": dict(
            sorted(unvalidated_predictions.items())
        ),
        "accuracy": float(accuracy_score(expected, predicted)),
        "macro_precision": float(macro[0]),
        "macro_recall": float(macro[1]),
        "macro_f1": float(macro[2]),
        "weighted_precision": float(weighted[0]),
        "weighted_recall": float(weighted[1]),
        "weighted_f1": float(weighted[2]),
        "per_class": {
            label: {
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
            }
            for index, label in enumerate(labels)
        },
        "confusion_matrix": {
            "labels": confusion_labels,
            "values": matrix.tolist(),
        },
    }


def evaluate_predictions(
    model,
    descriptions: list[str],
    expected: list[str],
    labels: list[str],
    all_labels: list[str] | None = None,
) -> dict:
    predicted = model.predict(descriptions)
    return calculate_metrics(
        expected,
        predicted.tolist(),
        labels,
        all_labels=all_labels,
    )


def evaluate_saved_model(
    dataset_path: str | Path,
    model_path: str | Path,
    test_size: float = DEFAULT_TEST_SIZE,
    random_state: int = DEFAULT_RANDOM_STATE,
    manual_dataset_path: str | Path | None = None,
) -> dict:
    descriptions, labels, _ = load_training_dataset(
        dataset_path,
        manual_dataset_path,
    )
    _, test_descriptions, _, test_labels = split_dataset(
        descriptions,
        labels,
        test_size=test_size,
        random_state=random_state,
    )
    model = joblib.load(model_path)
    return evaluate_predictions(
        model,
        test_descriptions,
        test_labels,
        sorted(set(test_labels)),
        all_labels=sorted(set(labels)),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate an exported classifier on the reproducible "
        "stratified holdout split."
    )
    parser.add_argument("--input", required=True, help="Módulo 04 CSV path.")
    parser.add_argument(
        "--manual-input",
        help="Optional manual examples CSV path.",
    )
    parser.add_argument("--model", required=True, help="Exported joblib path.")
    parser.add_argument("--test-size", type=float, default=DEFAULT_TEST_SIZE)
    parser.add_argument(
        "--random-state",
        type=int,
        default=DEFAULT_RANDOM_STATE,
    )
    arguments = parser.parse_args()

    metrics = evaluate_saved_model(
        arguments.input,
        arguments.model,
        test_size=arguments.test_size,
        random_state=arguments.random_state,
        manual_dataset_path=arguments.manual_input,
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())