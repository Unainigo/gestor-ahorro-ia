import json
import math
from functools import lru_cache
from pathlib import Path

import joblib

from app.core.config import settings


@lru_cache(maxsize=1)
def _load_classifier(model_directory: str, expected_version: str):
    directory = Path(model_directory)
    model_path = directory / "model.joblib"
    metadata_path = directory / "metadata.json"

    if not model_path.is_file():
        raise FileNotFoundError(f"Classifier model not found: {model_path}")
    if not metadata_path.is_file():
        raise FileNotFoundError(
            f"Classifier metadata not found: {metadata_path}"
        )

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("version") != expected_version:
        raise ValueError(
            "Classifier artifact version mismatch: "
            f"expected {expected_version!r}, got {metadata.get('version')!r}."
        )
    if metadata.get("selected_candidate") != "logistic_regression":
        raise ValueError(
            "Classifier artifact must contain the selected Logistic "
            "Regression pipeline."
        )

    model = joblib.load(model_path)
    if not callable(getattr(model, "predict_proba", None)):
        raise TypeError(
            "Classifier artifact must provide predict_proba()."
        )

    classifier = getattr(model, "named_steps", {}).get("classifier")
    if classifier is None or not hasattr(classifier, "classes_"):
        raise TypeError(
            "Classifier artifact must expose class labels in its "
            "'classifier' pipeline step."
        )
    return model


def predict_categories(
    descriptions: list[str],
) -> list[tuple[str, int]]:
    if not descriptions:
        return []
    if any(not description.strip() for description in descriptions):
        raise ValueError("ML inference requires non-empty descriptions.")

    model_directory = (
        Path(settings.CLASSIFIER_MODEL_PATH)
        / settings.CLASSIFIER_MODEL_VERSION
    )
    model = _load_classifier(
        str(model_directory),
        settings.CLASSIFIER_MODEL_VERSION,
    )
    classifier = model.named_steps["classifier"]
    probabilities = model.predict_proba(descriptions)
    class_labels = classifier.classes_

    predictions = []
    for row_probabilities in probabilities:
        if len(row_probabilities) != len(class_labels):
            raise ValueError(
                "Classifier returned probabilities with an unexpected "
                "number of classes."
            )
        class_probabilities = [
            (str(label), float(probability))
            for label, probability in zip(
                class_labels,
                row_probabilities,
                strict=True,
            )
        ]
        label, probability = max(
            class_probabilities,
            key=lambda item: item[1],
        )
        if (
            not math.isfinite(probability)
            or probability < 0
            or probability > 1
        ):
            raise ValueError(
                "Classifier returned an invalid probability."
            )
        predictions.append((label, int(round(probability * 100))))

    return predictions