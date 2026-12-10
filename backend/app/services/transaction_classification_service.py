import re
import unicodedata

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.schemas.classification import ClassificationCandidate


class TransactionClassificationService:
    MERCHANT_RULES = (
        (
            "supermarket",
            (
                "MERCADONA",
                "LIDL",
                "EROSKI",
                "CARREFOUR",
                "ALDI",
                "BM",
            ),
        ),
        (
            "gas_station",
            ("REPSOL", "CEPSA", "SHELL"),
        ),
        (
            "streaming",
            ("NETFLIX", "SPOTIFY", "DISNEY"),
        ),
        (
            "telephony",
            ("MOVISTAR", "VODAFONE", "ORANGE"),
        ),
        (
            "electricity",
            ("IBERDROLA", "ENDESA", "NATURGY"),
        ),
        (
            "restaurant",
            ("MCDONALDS", "BURGER KING", "KFC"),
        ),
        (
            "pharmacy",
            ("FARMACIA", "PHARMACY"),
        ),
        (
            "insurance",
            ("MAPFRE", "MUTUA MADRILENA", "ALLIANZ"),
        ),
        (
            "payroll",
            ("NOMINA", "SALARIO"),
        ),
        (
            "transfer",
            ("TRANSFERENCIA", "BIZUM", "TRF"),
        ),
    )

    PARTIAL_RULES = (
        (
            "supermarket",
            ("SUPERMERCADO", "ALIMENTACION"),
        ),
        (
            "gas_station",
            ("GASOLINERA", "COMBUSTIBLE"),
        ),
        (
            "restaurant",
            ("RESTAURANTE", "CAFETERIA", "BAR"),
        ),
        (
            "streaming",
            ("STREAMING", "SUSCRIPCION DIGITAL"),
        ),
        (
            "pharmacy",
            ("FARMACIA", "MEDICAMENTO"),
        ),
        (
            "insurance",
            ("SEGURO", "POLIZA"),
        ),
        (
            "electricity",
            ("ELECTRICIDAD", "RECIBO DE LA LUZ"),
        ),
        (
            "telephony",
            ("TELEFONIA", "TELEFONO", "INTERNET"),
        ),
    )

    @staticmethod
    def _normalize(description: str) -> str:
        normalized = unicodedata.normalize("NFKD", str(description))
        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(character)
        )
        normalized = normalized.upper()
        return " ".join(re.sub(r"[^A-Z0-9]+", " ", normalized).split())

    @staticmethod
    def _contains_phrase(text: str, phrase: str) -> bool:
        return f" {phrase} " in f" {text} "

    @staticmethod
    def _result(
        category_label: str,
        confidence_score: int,
    ) -> ClassificationCandidate:
        review_status = (
            ReviewStatus.PENDING_REVIEW
            if confidence_score < 80
            else ReviewStatus.NOT_REQUIRED
        )
        return ClassificationCandidate(
            category_label=category_label,
            confidence_score=confidence_score,
            classification_source=ClassificationSource.RULE_ENGINE,
            review_status=review_status,
        )

    @classmethod
    def _resolve_matches(
        cls,
        normalized: str,
        rules: tuple[tuple[str, tuple[str, ...]], ...],
    ) -> str | None:
        matches = [
            (category_label, phrase)
            for category_label, phrases in rules
            for phrase in phrases
            if cls._contains_phrase(normalized, phrase)
        ]
        if not matches:
            return None

        longest_match = max(len(phrase) for _, phrase in matches)
        labels = {
            label
            for label, phrase in matches
            if len(phrase) == longest_match
        }
        return labels.pop() if len(labels) == 1 else "other"

    @classmethod
    def classify_description(
        cls,
        description: str,
    ) -> ClassificationCandidate:
        normalized = cls._normalize(description)

        exact_matches = [
            category_label
            for category_label, aliases in cls.MERCHANT_RULES
            if normalized in aliases
        ]
        if exact_matches:
            if len(set(exact_matches)) == 1:
                return cls._result(exact_matches[0], 95)
            return cls._result("other", 0)

        strong_match = cls._resolve_matches(
            normalized,
            cls.MERCHANT_RULES,
        )
        if strong_match is not None:
            return cls._result(
                strong_match,
                85 if strong_match != "other" else 0,
            )

        partial_match = cls._resolve_matches(
            normalized,
            cls.PARTIAL_RULES,
        )
        if partial_match is not None:
            return cls._result(
                partial_match,
                70 if partial_match != "other" else 0,
            )

        return cls._result("other", 0)

    @classmethod
    def classify_transactions(
        cls,
        descriptions: list[str],
    ) -> list[dict[str, str | int]]:
        return [
            {
                "description": description,
                "category": result.category_label,
                "confidence_score": result.confidence_score,
                "classification_source": result.classification_source.value,
                "review_status": result.review_status.value,
            }
            for description in descriptions
            for result in [cls.classify_description(description)]
        ]

    @classmethod
    def classify_transaction(
        cls,
        description: str,
    ) -> ClassificationCandidate:
        return cls.classify_description(description)
