import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from classifiers.dataset import MANUAL_MAPPING_VERSION, load_training_dataset
from classifiers.evaluate_classifier import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    evaluate_predictions,
    split_dataset,
)
from classifiers.export_classifier import export_classifier


TFIDF_SETTINGS = {
    "analyzer": "char_wb",
    "ngram_range": [3, 5],
    "lowercase": True,
    "strip_accents": "unicode",
    "min_df": 1,
}


def build_text_pipeline(classifier) -> Pipeline:
    vectorizer_settings = dict(TFIDF_SETTINGS)
    vectorizer_settings["ngram_range"] = tuple(
        vectorizer_settings["ngram_range"]
    )
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(**vectorizer_settings)),
            ("classifier", classifier),
        ]
    )


def build_candidates() -> dict[str, object]:
    return {
        "baseline_majority": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": build_text_pipeline(
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=DEFAULT_RANDOM_STATE,
            )
        ),
        "linear_svm": build_text_pipeline(
            LinearSVC(
                class_weight="balanced",
                random_state=DEFAULT_RANDOM_STATE,
            )
        ),
    }


def train_and_export(
    dataset_path: str | Path,
    output_directory: str | Path,
    test_size: float = DEFAULT_TEST_SIZE,
    random_state: int = DEFAULT_RANDOM_STATE,
    manual_dataset_path: str | Path | None = None,
) -> dict:
    descriptions, labels, dataset_sha256 = load_training_dataset(
        dataset_path,
        manual_dataset_path,
    )
    (
        train_descriptions,
        test_descriptions,
        train_labels,
        test_labels,
    ) = split_dataset(
        descriptions,
        labels,
        test_size=test_size,
        random_state=random_state,
    )
    class_labels = sorted(set(test_labels))
    all_labels = sorted(set(labels))

    candidates = build_candidates()
    candidate_metrics = {}
    for candidate_name, candidate in candidates.items():
        candidate.fit(train_descriptions, train_labels)
        candidate_metrics[candidate_name] = evaluate_predictions(
            candidate,
            test_descriptions,
            test_labels,
            class_labels,
            all_labels=all_labels,
        )

    selected_candidate_name = "logistic_regression"
    selected_model = candidates[selected_candidate_name]
    output_path = Path(output_directory)
    metadata = {
        "name": "transaction-category-classifier",
        "version": output_path.name,
        "model_type": "classification",
        "framework": "scikit-learn",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "selected_candidate": selected_candidate_name,
        "dataset_sha256": dataset_sha256,
        "dataset_rows": len(labels),
        "train_rows": len(train_labels),
        "test_rows": len(test_labels),
        "class_distribution": dict(sorted(Counter(labels).items())),
        "evaluated_labels": class_labels,
        "training_only_singleton_labels": sorted(
            label for label, count in Counter(labels).items() if count == 1
        ),
        "manual_mapping_version": (
            MANUAL_MAPPING_VERSION if manual_dataset_path is not None else None
        ),
        "split": {
            "strategy": (
                "deterministic per-class stratified train/test split for "
                "labels with at least two examples; singleton examples are "
                "training-only"
            ),
            "test_size": test_size,
            "random_state": random_state,
        },
        "features": ["normalized_description"],
        "target": "training_label",
        "tfidf": TFIDF_SETTINGS,
        "classifier_parameters": {
            "max_iter": 1000,
            "class_weight": "balanced",
            "random_state": DEFAULT_RANDOM_STATE,
        },
        "library_versions": {
            "scikit-learn": version("scikit-learn"),
            "numpy": version("numpy"),
            "joblib": version("joblib"),
        },
        "candidate_metrics": candidate_metrics,
    }
    model_path, metadata_path = export_classifier(
        selected_model,
        output_path,
        metadata,
    )
    return {
        "selected_candidate": selected_candidate_name,
        "candidate_metrics": candidate_metrics,
        "model_path": str(model_path),
        "metadata_path": str(metadata_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Train and evaluate transaction classification datasets."
    )
    parser.add_argument("--input", required=True, help="Módulo 04 CSV path.")
    parser.add_argument(
        "--manual-input",
        help="Optional manual examples CSV path.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="New versioned model export directory.",
    )
    parser.add_argument("--test-size", type=float, default=DEFAULT_TEST_SIZE)
    parser.add_argument(
        "--random-state",
        type=int,
        default=DEFAULT_RANDOM_STATE,
    )
    arguments = parser.parse_args()

    result = train_and_export(
        arguments.input,
        arguments.output_dir,
        test_size=arguments.test_size,
        random_state=arguments.random_state,
        manual_dataset_path=arguments.manual_input,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())