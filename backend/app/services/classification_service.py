from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.ml.classifier.inference import predict_categories
from app.schemas.classification import ClassificationCandidate
from app.services.transaction_classification_service import (
    TransactionClassificationService,
)


class ClassificationService:
    ML_FALLBACK_CONFIDENCE_THRESHOLD = 80

    @classmethod
    def classify_descriptions(
        cls,
        descriptions: list[str],
        rule_descriptions: list[str] | None = None,
    ) -> list[ClassificationCandidate]:
        if rule_descriptions is None:
            rule_descriptions = descriptions
        elif len(rule_descriptions) != len(descriptions):
            raise ValueError(
                "Rule descriptions and normalized descriptions must have "
                "the same length."
            )

        classifications = [
            TransactionClassificationService.classify_description(
                description
            )
            for description in rule_descriptions
        ]
        fallback_indexes = [
            index
            for index, classification in enumerate(classifications)
            if classification.confidence_score
            < cls.ML_FALLBACK_CONFIDENCE_THRESHOLD
        ]
        if not fallback_indexes:
            return classifications

        predictions = predict_categories(
            [descriptions[index] for index in fallback_indexes]
        )
        if len(predictions) != len(fallback_indexes):
            raise RuntimeError(
                "ML classifier returned an unexpected number of predictions."
            )

        for index, (category_label, confidence_score) in zip(
            fallback_indexes,
            predictions,
            strict=True,
        ):
            classifications[index] = ClassificationCandidate(
                category_label=category_label,
                confidence_score=confidence_score,
                classification_source=ClassificationSource.ML_MODEL,
                review_status=ReviewStatus.PENDING_REVIEW,
            )

        return classifications
