import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.ml.classifier.inference import predict_categories


class ClassifierInferenceTests(unittest.TestCase):
    @patch("app.ml.classifier.inference._load_classifier")
    def test_predict_categories_returns_top_label_and_percent_confidence(
        self,
        load_classifier,
    ):
        classifier = SimpleNamespace(
            classes_=["other", "restaurant", "supermarket"]
        )
        model = SimpleNamespace(
            named_steps={"classifier": classifier},
            predict_proba=lambda descriptions: [
                [0.1, 0.876, 0.024]
                for _ in descriptions
            ],
        )
        load_classifier.return_value = model

        predictions = predict_categories(["NORMALIZED DESCRIPTION"])

        self.assertEqual(predictions, [("restaurant", 88)])
        load_classifier.assert_called_once()

    @patch("app.ml.classifier.inference._load_classifier")
    def test_predict_categories_rejects_invalid_probabilities(
        self,
        load_classifier,
    ):
        classifier = SimpleNamespace(classes_=["other"])
        model = SimpleNamespace(
            named_steps={"classifier": classifier},
            predict_proba=lambda _: [[1.1]],
        )
        load_classifier.return_value = model

        with self.assertRaisesRegex(ValueError, "invalid probability"):
            predict_categories(["NORMALIZED DESCRIPTION"])


if __name__ == "__main__":
    unittest.main()
