from collections import Counter
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.models.account import Account
from app.models.category import Category
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_classification_repository import (
    TransactionClassificationRepository,
)
from app.repositories.transaction_repository import TransactionRepository
from app.services.transaction_service import TransactionService


SECONDARY_TEST_ACCOUNT_ID = UUID("a328d0a6-32c9-499c-96e8-b0644a3f81a3")
HISTORICAL_TEST_ACCOUNT_ID = UUID("5825b6d8-6783-4618-8d9f-9a38000134ae")
SECONDARY_TEST_CORRECTION_MAP = {
    "REINT.CAJERO": "other",
    "COPR.AV.PAMPLONA": "housing",
    "RECIBO UNICO MYBOX": "other",
    "PRES.32054886340": "other",
    "SEVIAM ABIERTO": "insurance",
    "TRANSF.PENSION": "income",
    "T. VISA CLASSIC": "housing",
    "JAZZTEL": "telephony",
    "SOCIEDAD LAGUNAK": "leisure",
    "HACIENDA TRIBUTAR": "taxes",
    "EXTORNO SEV.ABIERTO": "insurance",
    "pago comunidad ve": "housing",
    "Derrama tuberias": "housing",
}
HISTORICAL_TEST_CORRECTION_MAP = {"WARHAMMER": "leisure"}
APPROVED_CORRECTION_PLANS = {
    SECONDARY_TEST_ACCOUNT_ID: SECONDARY_TEST_CORRECTION_MAP,
    HISTORICAL_TEST_ACCOUNT_ID: HISTORICAL_TEST_CORRECTION_MAP,
}
EXCLUDED_CONCEPTS = frozenset(
    {
        "EXCMO.AYTO.DE LAR",
        "CONTRATO 248888 -",
        "AYTO.DE BARANAIN",
    }
)
CORRECTION_REASON = "Corrección masiva aprobada manualmente"


@dataclass
class ConceptCorrectionSummary:
    concept: str
    training_label: str
    found: int = 0
    correctable: int = 0
    omitted: int = 0
    applied: int = 0
    omission_reasons: Counter[str] = field(default_factory=Counter)

    def as_dict(self, *, include_applied: bool) -> dict[str, object]:
        result: dict[str, object] = {
            "concept": self.concept,
            "training_label": self.training_label,
            "found": self.found,
            "correctable": self.correctable,
            "omitted": self.omitted,
            "omission_reasons": dict(sorted(self.omission_reasons.items())),
        }
        if include_applied:
            result["applied"] = self.applied
        return result


@dataclass
class BulkCorrectionReport:
    dry_run: bool
    concepts: list[ConceptCorrectionSummary]

    def as_dict(self) -> dict[str, object]:
        total_reasons: Counter[str] = Counter()
        for summary in self.concepts:
            total_reasons.update(summary.omission_reasons)

        total: dict[str, object] = {
            "found": sum(item.found for item in self.concepts),
            "correctable": sum(item.correctable for item in self.concepts),
            "omitted": sum(item.omitted for item in self.concepts),
            "omission_reasons": dict(sorted(total_reasons.items())),
        }
        if not self.dry_run:
            total["applied"] = sum(item.applied for item in self.concepts)

        result: dict[str, object] = {
            "concepts": [
                item.as_dict(include_applied=not self.dry_run)
                for item in self.concepts
            ],
            "total": total,
        }
        if not self.dry_run:
            result["mode"] = "apply"
        return result


class BulkClassificationCorrectionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.transaction_repository = TransactionRepository(db)
        self.classification_repository = (
            TransactionClassificationRepository(db)
        )
        self.category_repository = CategoryRepository(db)
        self.transaction_service = TransactionService(db)
    @staticmethod
    def _normalize(value: str | None) -> str:
        return (value or "").strip().casefold()

    @staticmethod
    def _enum_value(value: object) -> object:
        return getattr(value, "value", value)

    def _new_report(
        self,
        *,
        dry_run: bool,
        correction_map: dict[str, str],
    ) -> BulkCorrectionReport:
        return BulkCorrectionReport(
            dry_run=dry_run,
            concepts=[
                ConceptCorrectionSummary(concept, label)
                for concept, label in correction_map.items()
            ],
        )

    async def _get_account_owner(
        self,
        account_id: UUID,
        *,
        for_update: bool = False,
    ) -> UUID:
        query = select(Account.user_id).where(
            Account.id == account_id,
            Account.is_active.is_(True),
            Account.deleted_at.is_(None),
        )
        if for_update:
            query = query.with_for_update()
        result = await self.db.execute(query)
        owner_id = result.scalar_one_or_none()
        if owner_id is None:
            raise LookupError("Active secondary test account not found")
        return owner_id

    async def _resolve_categories(
        self,
        *,
        correction_map: dict[str, str],
        for_update: bool = False,
    ) -> dict[str, Category]:
        labels = set(correction_map.values())
        categories = await self.category_repository.get_active_by_training_labels(
            labels,
            for_update=for_update,
        )
        by_label = {category.training_label: category for category in categories}
        missing = sorted(labels - by_label.keys())
        if missing:
            raise ValueError(
                "Missing active correction categories: "
                + ", ".join(missing)
            )
        return by_label

    def _omission_reason(
        self,
        *,
        account_id: UUID,
        transaction_account_id: UUID,
        deleted_at: object,
        normalized_description: str | None,
        is_user_verified: bool,
        latest_status: ReviewStatus | str | None,
        latest_source: ClassificationSource | str | None,
        map_by_key: dict[str, tuple[str, str]],
    ) -> str | None:
        if transaction_account_id != account_id:
            return "account_mismatch"
        if deleted_at is not None:
            return "deleted"

        key = self._normalize(normalized_description)
        if key not in map_by_key:
            return "concept_outside_map"
        if latest_status is None and latest_source is None:
            return "no_latest_classification"
        if (
            self._enum_value(latest_source)
            == ClassificationSource.USER_CORRECTION.value
        ):
            return "latest_user_correction"
        if is_user_verified:
            return "user_verified"
        if self._enum_value(latest_status) not in {
            ReviewStatus.PENDING_REVIEW.value,
            ReviewStatus.NOT_REQUIRED.value,
        }:
            return "latest_status_not_eligible"
        return None

    def _build_preview(
        self,
        rows: list[
            tuple[
                UUID,
                object,
                str | None,
                bool,
                ReviewStatus | None,
                ClassificationSource | None,
            ]
        ],
        account_id: UUID,
        correction_map: dict[str, str],
        map_by_key: dict[str, tuple[str, str]],
    ) -> BulkCorrectionReport:
        report = self._new_report(
            dry_run=True,
            correction_map=correction_map,
        )
        summaries = {
            self._normalize(item.concept): item for item in report.concepts
        }

        for (
            row_account_id,
            deleted_at,
            normalized_description,
            is_user_verified,
            review_status,
            classification_source,
        ) in rows:
            if row_account_id != account_id or deleted_at is not None:
                continue
            key = self._normalize(normalized_description)
            summary = summaries.get(key)
            if summary is None:
                continue

            summary.found += 1
            reason = self._omission_reason(
                account_id=account_id,
                transaction_account_id=row_account_id,
                deleted_at=deleted_at,
                normalized_description=normalized_description,
                is_user_verified=is_user_verified,
                latest_status=review_status,
                latest_source=classification_source,
                map_by_key=map_by_key,
            )
            if reason is None:
                summary.correctable += 1
            else:
                summary.omitted += 1
                summary.omission_reasons[reason] += 1

        return report

    async def _run_dry_run(
        self,
        account_id: UUID,
        correction_map: dict[str, str],
        map_by_key: dict[str, tuple[str, str]],
    ) -> BulkCorrectionReport:
        if self.db.in_transaction():
            raise RuntimeError(
                "Bulk correction requires a session without an active transaction"
            )

        transaction = self.db.begin()
        await transaction.start()
        try:
            if self.db.get_bind().dialect.name == "postgresql":
                await self.db.execute(text("SET TRANSACTION READ ONLY"))

            await self._get_account_owner(account_id)
            await self._resolve_categories(correction_map=correction_map)
            rows = (
                await self.transaction_repository
                .get_bulk_classification_preview_rows(
                    account_id,
                    set(map_by_key),
                )
            )
            return self._build_preview(
                rows,
                account_id,
                correction_map,
                map_by_key,
            )
        finally:
            if transaction.is_active:
                await transaction.rollback()

    async def _run_apply(
        self,
        account_id: UUID,
        batch_size: int,
        correction_map: dict[str, str],
        map_by_key: dict[str, tuple[str, str]],
    ) -> BulkCorrectionReport:
        report = await self._run_dry_run(
            account_id,
            correction_map,
            map_by_key,
        )
        summaries = {
            self._normalize(item.concept): item for item in report.concepts
        }

        while True:
            transaction = self.db.begin()
            await transaction.start()
            try:
                owner_id = await self._get_account_owner(
                    account_id,
                    for_update=True,
                )
                categories = await self._resolve_categories(
                    correction_map=correction_map,
                    for_update=True,
                )
                candidates = (
                    await self.transaction_repository
                    .get_bulk_classification_candidates(
                        account_id,
                        set(map_by_key),
                        batch_size,
                    )
                )
                if not candidates:
                    await transaction.rollback()
                    break

                batch_applied = 0
                for candidate, selected_key in candidates:
                    summary = summaries.get(selected_key)
                    if summary is None:
                        continue

                    latest_event = (
                        await self.classification_repository
                        .get_latest_for_transaction(candidate.id)
                    )
                    reason = self._omission_reason(
                        account_id=account_id,
                        transaction_account_id=candidate.account_id,
                        deleted_at=candidate.deleted_at,
                        normalized_description=candidate.normalized_description,
                        is_user_verified=candidate.is_user_verified,
                        latest_status=(
                            latest_event.review_status
                            if latest_event is not None
                            else None
                        ),
                        latest_source=(
                            latest_event.classification_source
                            if latest_event is not None
                            else None
                        ),
                        map_by_key=map_by_key,
                    )
                    if (
                        reason is None
                        and self._normalize(candidate.normalized_description)
                        != selected_key
                    ):
                        reason = "concept_changed"

                    if reason is not None:
                        summary.correctable -= 1
                        summary.omitted += 1
                        summary.omission_reasons[reason] += 1
                        continue

                    _, training_label = map_by_key[selected_key]
                    self.transaction_service._apply_classification_correction(
                        transaction=candidate,
                        category=categories[training_label],
                        user_id=owner_id,
                        previous_event=latest_event,
                        reason=CORRECTION_REASON,
                    )
                    summary.applied += 1
                    batch_applied += 1

                if batch_applied:
                    await self.db.flush()
                    await transaction.commit()
                else:
                    await transaction.rollback()
            except Exception:
                if transaction.is_active:
                    await transaction.rollback()
                raise

        report.dry_run = False
        return report

    async def run(
        self,
        *,
        account_id: UUID = SECONDARY_TEST_ACCOUNT_ID,
        batch_size: int = 100,
        dry_run: bool = True,
    ) -> BulkCorrectionReport:
        correction_map = APPROVED_CORRECTION_PLANS.get(account_id)
        if correction_map is None:
            raise ValueError(
                "This tool is restricted to explicitly approved accounts"
            )
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        map_by_key = {
            self._normalize(concept): (concept, training_label)
            for concept, training_label in correction_map.items()
        }
        if account_id == SECONDARY_TEST_ACCOUNT_ID:
            excluded_keys = {
                self._normalize(item) for item in EXCLUDED_CONCEPTS
            }
            if map_by_key.keys() & excluded_keys:
                raise ValueError(
                    "An excluded concept is present in the correction map"
                )

        if dry_run:
            return await self._run_dry_run(
                account_id,
                correction_map,
                map_by_key,
            )
        return await self._run_apply(
            account_id,
            batch_size,
            correction_map,
            map_by_key,
        )
