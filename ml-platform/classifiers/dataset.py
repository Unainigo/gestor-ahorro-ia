import csv
import hashlib
from pathlib import Path


ACTIVE_TRAINING_LABELS = frozenset(
    {
        "education",
        "electricity",
        "food",
        "gas_station",
        "health",
        "housing",
        "income",
        "insurance",
        "leisure",
        "other",
        "payroll",
        "pharmacy",
        "restaurant",
        "streaming",
        "subscriptions",
        "supermarket",
        "supplies",
        "taxes",
        "telephony",
        "transfer",
        "transport",
    }
)

MANUAL_LABEL_MAP = {
    "benefits": "income",
    "cash_withdrawal": "other",
    "debt": "other",
    "debt_collection": "other",
    "entertainment": "leisure",
    "food": "food",
    "fuel": "gas_station",
    "gifts": "other",
    "health": "health",
    "hobby": "leisure",
    "household_goods": "other",
    "household_services": "other",
    "legal_services": "other",
    "miscellaneous": "other",
    "parking": "transport",
    "reimbursement": "other",
    "restaurant": "restaurant",
    "salary": "payroll",
    "subscription": "subscriptions",
    "supermarket": "supermarket",
    "telecommunications": "telephony",
    "transfer": "transfer",
    "utilities": "supplies",
}
MANUAL_MAPPING_VERSION = "1"

REQUIRED_COLUMNS = {
    "normalized_description",
    "category_id",
    "training_label",
    "classification_source",
    "confidence_score",
    "occurrence_count",
}
MANUAL_REQUIRED_COLUMNS = {"normalized_description", "training_label"}


def _read_examples(
    path: Path,
    required_columns: set[str],
    source_name: str,
) -> list[tuple[int, str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"{source_name} not found: {path}")

    examples = []
    with path.open("r", encoding="utf-8-sig", newline="") as dataset_file:
        reader = csv.DictReader(dataset_file)
        if reader.fieldnames is None:
            raise ValueError(f"{source_name} is empty or has no CSV header.")

        missing_columns = required_columns.difference(reader.fieldnames)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(
                f"{source_name} is missing columns: {missing}"
            )

        for line_number, row in enumerate(reader, start=2):
            description = (row["normalized_description"] or "").strip()
            label = (row["training_label"] or "").strip()
            if not description or not label:
                raise ValueError(
                    f"{source_name} rows must contain a non-empty "
                    f"description and label (line {line_number})."
                )
            examples.append((line_number, description, label))

    if not examples:
        raise ValueError(f"{source_name} contains no examples.")
    return examples


def _map_manual_label(
    description: str,
    label: str,
    line_number: int,
) -> str:
    if label == "travel":
        travel_mappings = {
            "blablacar": "transport",
            "casa rural": "leisure",
        }
        mapped_label = travel_mappings.get(description.casefold())
        if mapped_label is None:
            raise ValueError(
                "Manual travel example has no approved category mapping "
                f"(line {line_number}): {description!r}."
            )
    else:
        mapped_label = MANUAL_LABEL_MAP.get(label, label)

    if mapped_label not in ACTIVE_TRAINING_LABELS:
        raise ValueError(
            "Manual dataset contains an unknown or inactive training_label "
            f"(line {line_number}): {label!r}."
        )
    return mapped_label


def load_training_dataset(
    dataset_path: str | Path,
    manual_dataset_path: str | Path | None = None,
) -> tuple[list[str], list[str], str]:
    sources = [
        (
            "Módulo 04 dataset",
            Path(dataset_path),
            REQUIRED_COLUMNS,
            False,
        )
    ]
    if manual_dataset_path is not None:
        sources.append(
            (
                "Manual training dataset",
                Path(manual_dataset_path),
                MANUAL_REQUIRED_COLUMNS,
                True,
            )
        )

    descriptions: list[str] = []
    labels: list[str] = []
    seen_descriptions: dict[str, tuple[str, str]] = {}
    digest = hashlib.sha256()

    for source_name, path, required_columns, is_manual in sources:
        examples = _read_examples(path, required_columns, source_name)
        digest.update(source_name.encode("utf-8"))
        digest.update(b"\0")
        with path.open("rb") as dataset_file:
            for chunk in iter(lambda: dataset_file.read(1024 * 1024), b""):
                digest.update(chunk)
        digest.update(b"\0")

        for line_number, description, raw_label in examples:
            label = (
                _map_manual_label(description, raw_label, line_number)
                if is_manual
                else raw_label
            )
            if label not in ACTIVE_TRAINING_LABELS:
                raise ValueError(
                    f"{source_name} contains an unknown or inactive "
                    f"training_label (line {line_number}): {raw_label!r}."
                )

            description_key = description.casefold()
            previous = seen_descriptions.get(description_key)
            if previous is not None:
                previous_label, previous_source = previous
                if previous_label != label:
                    raise ValueError(
                        "A normalized description has conflicting labels "
                        f"after mapping in {source_name} (line {line_number}): "
                        f"{description!r} maps to {previous_label!r} in "
                        f"{previous_source} and {label!r}."
                    )
                raise ValueError(
                    "Training datasets contain a duplicate normalized "
                    f"description in {source_name} (line {line_number}): "
                    f"{description!r}."
                )

            seen_descriptions[description_key] = (label, source_name)
            descriptions.append(description)
            labels.append(label)

    return descriptions, labels, digest.hexdigest()
