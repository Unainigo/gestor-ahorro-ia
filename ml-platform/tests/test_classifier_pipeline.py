import csv
import json
import tempfile
import unittest
from pathlib import Path

import joblib

from classifiers.dataset import load_training_dataset
from classifiers.evaluate_classifier import evaluate_saved_model, split_dataset
from classifiers.train_classifier import train_and_export


class ClassifierPipelineTests(unittest.TestCase):
    def write_dataset(self, path: Path) -> None:
        rows = []
        merchants = {
            "supermarket": ("MERCADONA", "SUPERMERCADO"),
            "gas_station": ("REPSOL GASOLINA", "ESTACION REPSOL"),
            "streaming": ("NETFLIX", "SPOTIFY PREMIUM"),
        }
        for label, descriptions in merchants.items():
            for index in range(10):
                rows.append(
                    {
                        "normalized_description": (
                            f"{descriptions[index % len(descriptions)]} "
                            f"COMPRA {index}"
                        ),
                        "category_id": f"category-{label}",
                        "training_label": label,
                        "classification_source": "USER_CORRECTION",
                        "confidence_score": "",
                        "occurrence_count": "1",
                    }
                )

        with path.open("w", encoding="utf-8", newline="") as dataset_file:
            writer = csv.DictWriter(
                dataset_file,
                fieldnames=[
                    "normalized_description",
                    "category_id",
                    "training_label",
                    "classification_source",
                    "confidence_score",
                    "occurrence_count",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)

    def write_manual_dataset(
        self,
        path: Path,
        rows: list[tuple[str, str]],
    ) -> None:
        with path.open("w", encoding="utf-8", newline="") as dataset_file:
            writer = csv.DictWriter(
                dataset_file,
                fieldnames=["normalized_description", "training_label"],
            )
            writer.writeheader()
            writer.writerows(
                {
                    "normalized_description": description,
                    "training_label": label,
                }
                for description, label in rows
            )

    def test_training_evaluation_and_exported_model_load(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            dataset_path = root / "training_dataset.csv"
            output_directory = root / "export" / "0.1.0"
            self.write_dataset(dataset_path)

            result = train_and_export(dataset_path, output_directory)

            model_path = Path(result["model_path"])
            metadata_path = Path(result["metadata_path"])
            self.assertTrue(model_path.is_file())
            self.assertTrue(metadata_path.is_file())
            self.assertEqual(
                set(result["candidate_metrics"]),
                {
                    "baseline_majority",
                    "logistic_regression",
                    "linear_svm",
                },
            )

            model = joblib.load(model_path)
            self.assertEqual(
                model.predict(["MERCADONA COMPRA 55"]).shape,
                (1,),
            )

            saved_metrics = evaluate_saved_model(dataset_path, model_path)
            trained_metrics = result["candidate_metrics"][
                "logistic_regression"
            ]
            self.assertAlmostEqual(
                saved_metrics["macro_f1"],
                trained_metrics["macro_f1"],
            )

            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            self.assertEqual(
                metadata["selected_candidate"],
                "logistic_regression",
            )
            self.assertEqual(metadata["dataset_rows"], 30)

    def test_manual_examples_are_mapped_to_active_categories(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            dataset_path = root / "training_dataset.csv"
            manual_path = root / "manual_training_examples.csv"
            self.write_dataset(dataset_path)
            self.write_manual_dataset(
                manual_path,
                [
                    ("BLABLACAR", "travel"),
                    ("CASA RURAL", "travel"),
                    ("CONSUMIS", "reimbursement"),
                    ("FACTURA MOVIL", "telephony"),
                ],
            )

            descriptions, labels, digest = load_training_dataset(
                dataset_path,
                manual_path,
            )

            mapped = dict(zip(descriptions[-4:], labels[-4:]))
            self.assertEqual(mapped["BLABLACAR"], "transport")
            self.assertEqual(mapped["CASA RURAL"], "leisure")
            self.assertEqual(mapped["CONSUMIS"], "other")
            self.assertEqual(mapped["FACTURA MOVIL"], "telephony")
            self.assertEqual(len(digest), 64)

    def test_rejects_conflicting_description_labels(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dataset_path = Path(temporary_directory) / "conflicting.csv"
            self.write_dataset(dataset_path)

            with dataset_path.open(
                "a",
                encoding="utf-8",
                newline="",
            ) as dataset_file:
                writer = csv.writer(dataset_file)
                writer.writerow(
                    [
                        "MERCADONA COMPRA 0",
                        "category-other",
                        "other",
                        "RULE_ENGINE",
                        "90",
                        "1",
                    ]
                )

            with self.assertRaisesRegex(ValueError, "conflicting labels"):
                load_training_dataset(dataset_path)

    def test_rejects_conflicts_after_manual_label_mapping(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            dataset_path = root / "training_dataset.csv"
            manual_path = root / "manual_training_examples.csv"
            self.write_dataset(dataset_path)
            self.write_manual_dataset(
                manual_path,
                [("MERCADONA COMPRA 0", "food")],
            )

            with self.assertRaisesRegex(
                ValueError,
                "conflicting labels after mapping",
            ):
                train_and_export(
                    dataset_path,
                    root / "export" / "0.1.0",
                    manual_dataset_path=manual_path,
                )

    def test_rejects_manual_labels_outside_the_active_catalog(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            dataset_path = root / "training_dataset.csv"
            manual_path = root / "manual_training_examples.csv"
            self.write_dataset(dataset_path)
            self.write_manual_dataset(
                manual_path,
                [("NEW CATEGORY EXAMPLE", "new_category")],
            )

            with self.assertRaisesRegex(ValueError, "unknown or inactive"):
                load_training_dataset(dataset_path, manual_path)

    def test_singleton_categories_are_training_only(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            dataset_path = root / "training_dataset.csv"
            output_directory = root / "export" / "0.1.0"
            self.write_dataset(dataset_path)
            with dataset_path.open(
                "a",
                encoding="utf-8",
                newline="",
            ) as dataset_file:
                writer = csv.writer(dataset_file)
                writer.writerow(
                    [
                        "HEALTH SERVICE",
                        "category-health",
                        "health",
                        "USER_CORRECTION",
                        "",
                        "1",
                    ]
                )

            result = train_and_export(dataset_path, output_directory)
            model = joblib.load(result["model_path"])
            metadata = json.loads(
                Path(result["metadata_path"]).read_text(encoding="utf-8")
            )
            metrics = evaluate_saved_model(dataset_path, result["model_path"])

            self.assertEqual(
                metadata["training_only_singleton_labels"],
                ["health"],
            )
            self.assertEqual(metadata["train_rows"], 25)
            self.assertEqual(metadata["test_rows"], 6)
            self.assertEqual(
                set(metadata["evaluated_labels"]),
                {"gas_station", "streaming", "supermarket"},
            )
            self.assertIn("health", model.named_steps["classifier"].classes_)
            self.assertIn("health", metrics["unvalidated_labels"])
            self.assertNotIn("health", metrics["evaluated_labels"])

    def test_split_is_reproducible_and_covers_all_supported_classes(self):
        descriptions = [
            f"{label} DESCRIPTION {index}"
            for label in ("supermarket", "gas_station", "streaming")
            for index in range(10)
        ]
        labels = [
            label
            for label in ("supermarket", "gas_station", "streaming")
            for _ in range(10)
        ]
        descriptions.append("SINGLETON HEALTH")
        labels.append("health")

        first_split = split_dataset(descriptions, labels)
        second_split = split_dataset(descriptions, labels)

        self.assertEqual(first_split, second_split)
        self.assertEqual(
            set(first_split[3]),
            {"gas_station", "streaming", "supermarket"},
        )
        self.assertIn("health", first_split[2])
        self.assertNotIn("health", first_split[3])


if __name__ == "__main__":
    unittest.main()
