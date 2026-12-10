import contextlib
import io
import json
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from sqlalchemy.dialects import postgresql

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.scripts.apply_classification_corrections import (
    CONFIRMATION_PHRASE,
    _validate_args,
    build_parser,
)
from app.services.bulk_classification_correction_service import (
    SECONDARY_TEST_ACCOUNT_ID,
    SECONDARY_TEST_CORRECTION_MAP,
    APPROVED_CORRECTION_PLANS,
    EXCLUDED_CONCEPTS,
    HISTORICAL_TEST_ACCOUNT_ID,
    HISTORICAL_TEST_CORRECTION_MAP,
    BulkClassificationCorrectionService,
)


OWNER_ID = uuid4()


class _FakeTransaction:
    def __init__(
        self,
        concept,
        *,
        account_id=SECONDARY_TEST_ACCOUNT_ID,
        deleted_at=None,
        is_user_verified=False,
        latest_status=ReviewStatus.PENDING_REVIEW,
        latest_source=ClassificationSource.ML_MODEL,
    ):
        self.id = uuid4()
        self.account_id = account_id
        self.deleted_at = deleted_at
        self.normalized_description = concept
        self.is_user_verified = is_user_verified
        self.category_id = uuid4()
        self.description = "unchanged raw description"
        self.transaction_date = date(2026, 12, 1)
        self.amount = Decimal("12.34")
        self.currency = "EUR"
        self.external_transaction_id = "unchanged external id"
        self.source_file = "unchanged source"
        self.classifications = [
            SimpleNamespace(
                id=uuid4(),
                review_status=latest_status,
                classification_source=latest_source,
            )
        ]


class _FakeTransactionContext:
    def __init__(self, db):
        self.db = db
        self.snapshots = [
            (
                transaction,
                transaction.category_id,
                transaction.is_user_verified,
                list(transaction.classifications),
            )
            for transaction in db.transactions
        ]
        self.added_length = len(db.added)
        self.is_active = False

    async def start(self):
        self.is_active = True
        self.db.active_transaction = True
        return self

    async def commit(self):
        self.db.commits += 1
        self.is_active = False
        self.db.active_transaction = False

    async def rollback(self):
        self.db.rollbacks += 1
        for transaction, category_id, verified, events in self.snapshots:
            transaction.category_id = category_id
            transaction.is_user_verified = verified
            transaction.classifications[:] = events
        del self.db.added[self.added_length :]
        self.is_active = False
        self.db.active_transaction = False


class _FakeDb:
    def __init__(self, transactions=None):
        self.transactions = transactions or []
        self.added = []
        self.add = Mock(side_effect=self.added.append)
        self.flush = AsyncMock()
        self.commits = 0
        self.rollbacks = 0
        self.active_transaction = False
        self.in_transaction = Mock(
            side_effect=lambda: self.active_transaction
        )
        self.get_bind = Mock(
            return_value=SimpleNamespace(
                dialect=SimpleNamespace(name="sqlite")
            )
        )

    def begin(self):
        return _FakeTransactionContext(self)

    async def execute(self, statement):
        self.assert_statement_received(statement)
        raise AssertionError("Unexpected database query in this test.")

    @staticmethod
    def assert_statement_received(statement):
        if statement is None:
            raise AssertionError("Expected a database statement.")


class BulkClassificationCorrectionServiceTests(
    unittest.IsolatedAsyncioTestCase
):
    def _service(self, transactions=None, *, account_id=SECONDARY_TEST_ACCOUNT_ID):
        db = _FakeDb(transactions)
        service = BulkClassificationCorrectionService(db)
        service._get_account_owner = AsyncMock(return_value=OWNER_ID)
        categories = {
            label: SimpleNamespace(id=uuid4(), training_label=label)
            for label in set(APPROVED_CORRECTION_PLANS[account_id].values())
        }
        service.category_repository.get_active_by_training_labels = (
            AsyncMock(return_value=list(categories.values()))
        )
        return service, db, categories

    @staticmethod
    def _preview_record(
        concept,
        *,
        account_id=SECONDARY_TEST_ACCOUNT_ID,
        deleted_at=None,
        verified=False,
        status=ReviewStatus.PENDING_REVIEW,
        source=ClassificationSource.ML_MODEL,
    ):
        return (account_id, deleted_at, concept, verified, status, source)

    async def test_dry_run_is_read_only_and_returns_only_aggregate_fields(self):
        service, db, _ = self._service()
        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock(
                return_value=[
                    self._preview_record("REINT.CAJERO"),
                ]
            )
        )

        report = await service.run()
        result = report.as_dict()

        self.assertTrue(report.dry_run)
        self.assertEqual(result["total"]["found"], 1)
        self.assertEqual(result["total"]["correctable"], 1)
        self.assertEqual(result["total"]["omitted"], 0)
        self.assertEqual(db.rollbacks, 1)
        self.assertEqual(db.commits, 0)
        db.add.assert_not_called()
        db.flush.assert_not_awaited()
        self.assertNotIn("amount", json.dumps(result))
        self.assertNotIn("transaction_id", json.dumps(result))
        self.assertNotIn("account_id", json.dumps(result))

    async def test_preview_scopes_active_rows_and_aggregates_omission_reasons(self):
        service, _, _ = self._service()
        now = datetime.now(timezone.utc)
        report = service._build_preview(
            [
                self._preview_record("REINT.CAJERO"),
                self._preview_record(
                    "REINT.CAJERO",
                    status=ReviewStatus.REVIEWED,
                ),
                self._preview_record(
                    "REINT.CAJERO",
                    source=ClassificationSource.USER_CORRECTION,
                ),
                self._preview_record(
                    "REINT.CAJERO",
                    verified=True,
                ),
                self._preview_record(
                    "REINT.CAJERO",
                    status=None,
                    source=None,
                ),
                self._preview_record(
                    "REINT.CAJERO",
                    account_id=uuid4(),
                ),
                self._preview_record(
                    "REINT.CAJERO",
                    deleted_at=now,
                ),
                self._preview_record("CONCEPTO AJENO"),
                self._preview_record("EXCMO.AYTO.DE LAR"),
            ],
            SECONDARY_TEST_ACCOUNT_ID,
            SECONDARY_TEST_CORRECTION_MAP,
            {
                service._normalize(concept): (concept, label)
                for concept, label in SECONDARY_TEST_CORRECTION_MAP.items()
            },
        )

        summary = next(
            item for item in report.concepts if item.concept == "REINT.CAJERO"
        )
        self.assertEqual(summary.found, 5)
        self.assertEqual(summary.correctable, 1)
        self.assertEqual(summary.omitted, 4)
        self.assertEqual(
            summary.omission_reasons,
            {
                "latest_status_not_eligible": 1,
                "latest_user_correction": 1,
                "no_latest_classification": 1,
                "user_verified": 1,
            },
        )
        self.assertNotIn(
            "EXCMO.AYTO.DE LAR",
            {item.concept for item in report.concepts},
        )
        self.assertEqual(len(report.concepts), len(SECONDARY_TEST_CORRECTION_MAP))

    async def test_warhammer_not_required_is_correctable_unless_protected(self):
        service, _, _ = self._service(account_id=HISTORICAL_TEST_ACCOUNT_ID)
        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock(
                return_value=[
                    self._preview_record(
                        " WARHAMMER ",
                        account_id=HISTORICAL_TEST_ACCOUNT_ID,
                        status=ReviewStatus.NOT_REQUIRED,
                        source=ClassificationSource.RULE_ENGINE,
                    ),
                    self._preview_record(
                        "WARHAMMER",
                        account_id=HISTORICAL_TEST_ACCOUNT_ID,
                        status=ReviewStatus.NOT_REQUIRED,
                        source=ClassificationSource.USER_CORRECTION,
                    ),
                    self._preview_record(
                        "WARHAMMER",
                        account_id=HISTORICAL_TEST_ACCOUNT_ID,
                        status=ReviewStatus.NOT_REQUIRED,
                        source=ClassificationSource.RULE_ENGINE,
                        verified=True,
                    ),
                ]
            )
        )
        report = await service.run(account_id=HISTORICAL_TEST_ACCOUNT_ID)

        summary = next(
            item for item in report.concepts if item.concept == "WARHAMMER"
        )
        self.assertEqual(summary.training_label, "leisure")
        self.assertEqual(summary.found, 3)
        self.assertEqual(summary.correctable, 1)
        self.assertEqual(summary.omitted, 2)
        self.assertEqual(
            summary.omission_reasons,
            {"latest_user_correction": 1, "user_verified": 1},
        )
        self.assertEqual(
            {item.concept for item in report.concepts},
            {"WARHAMMER"},
        )
        service.transaction_repository.get_bulk_classification_preview_rows.assert_awaited_once_with(
            HISTORICAL_TEST_ACCOUNT_ID,
            {"warhammer"},
        )

    async def test_secondary_test_uses_only_its_approved_corrections(self):
        service, _, _ = self._service()
        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock(
                return_value=[
                    self._preview_record("REINT.CAJERO"),
                    self._preview_record("WARHAMMER"),
                ]
            )
        )

        report = await service.run()

        self.assertEqual(
            {item.concept for item in report.concepts},
            set(SECONDARY_TEST_CORRECTION_MAP),
        )
        self.assertNotIn("WARHAMMER", SECONDARY_TEST_CORRECTION_MAP)
        service.transaction_repository.get_bulk_classification_preview_rows.assert_awaited_once_with(
            SECONDARY_TEST_ACCOUNT_ID,
            {concept.strip().casefold() for concept in SECONDARY_TEST_CORRECTION_MAP},
        )

    async def test_historical_plan_contains_only_warhammer(self):
        self.assertEqual(
            APPROVED_CORRECTION_PLANS[HISTORICAL_TEST_ACCOUNT_ID],
            HISTORICAL_TEST_CORRECTION_MAP,
        )
        self.assertEqual(HISTORICAL_TEST_CORRECTION_MAP, {"WARHAMMER": "leisure"})
        self.assertNotIn("WARHAMMER", SECONDARY_TEST_CORRECTION_MAP)

    async def test_category_resolution_aborts_before_candidate_query(self):
        service, db, categories = self._service()
        categories.pop("housing")
        service.category_repository.get_active_by_training_labels = (
            AsyncMock(return_value=list(categories.values()))
        )
        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock()
        )

        with self.assertRaisesRegex(ValueError, "housing"):
            await service.run()

        service.transaction_repository.get_bulk_classification_preview_rows.assert_not_awaited()
        self.assertEqual(db.rollbacks, 1)
        db.add.assert_not_called()
        db.flush.assert_not_awaited()

    async def test_correction_uses_shared_logic_for_not_required_classification(self):
        transaction = _FakeTransaction(
            "WARHAMMER",
            account_id=HISTORICAL_TEST_ACCOUNT_ID,
            latest_status=ReviewStatus.NOT_REQUIRED,
            latest_source=ClassificationSource.RULE_ENGINE,
        )
        previous_event = transaction.classifications[0]
        previous_id = previous_event.id
        old_category_id = transaction.category_id
        old_values = (
            transaction.description,
            transaction.normalized_description,
            transaction.transaction_date,
            transaction.amount,
            transaction.account_id,
            transaction.currency,
            transaction.external_transaction_id,
            transaction.source_file,
        )
        service, db, categories = self._service(
            [transaction],
            account_id=HISTORICAL_TEST_ACCOUNT_ID,
        )
        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock(
                return_value=[
                    self._preview_record(
                        "WARHAMMER",
                        account_id=HISTORICAL_TEST_ACCOUNT_ID,
                        status=ReviewStatus.NOT_REQUIRED,
                        source=ClassificationSource.RULE_ENGINE,
                    ),
                ]
            )
        )
        service.transaction_repository.get_bulk_classification_candidates = (
            AsyncMock(
                side_effect=[
                    [(transaction, "warhammer")],
                    [],
                ]
            )
        )
        service.classification_repository.get_latest_for_transaction = (
            AsyncMock(return_value=previous_event)
        )
        service.transaction_service.repository.update = AsyncMock(
            side_effect=AssertionError("Bulk apply must not commit per row.")
        )

        report = await service.run(
            account_id=HISTORICAL_TEST_ACCOUNT_ID,
            dry_run=False,
            batch_size=10,
        )

        event = transaction.classifications[-1]
        self.assertEqual(transaction.category_id, categories["leisure"].id)
        self.assertNotEqual(transaction.category_id, old_category_id)
        self.assertTrue(transaction.is_user_verified)
        self.assertEqual(event.classification_source, ClassificationSource.USER_CORRECTION)
        self.assertEqual(event.review_status, ReviewStatus.REVIEWED)
        self.assertEqual(event.previous_classification_id, previous_id)
        self.assertIsNone(event.confidence_score)
        self.assertEqual(len(transaction.classifications), 2)
        self.assertIs(transaction.classifications[0], previous_event)
        self.assertEqual(
            (
                transaction.description,
                transaction.normalized_description,
                transaction.transaction_date,
                transaction.amount,
                transaction.account_id,
                transaction.currency,
                transaction.external_transaction_id,
                transaction.source_file,
            ),
            old_values,
        )
        summary = next(
            item for item in report.concepts if item.concept == "WARHAMMER"
        )
        self.assertEqual(summary.applied, 1)
        self.assertEqual(db.commits, 1)
        self.assertEqual(db.rollbacks, 2)
        db.flush.assert_awaited_once()

    async def test_second_apply_is_idempotent(self):
        transaction = _FakeTransaction("REINT.CAJERO")
        service, db, _ = self._service([transaction])

        async def preview_rows(account_id, descriptions):
            _ = account_id, descriptions
            latest = transaction.classifications[-1]
            return [
                self._preview_record(
                    transaction.normalized_description,
                    verified=transaction.is_user_verified,
                    status=latest.review_status,
                    source=latest.classification_source,
                )
            ]

        async def candidates(account_id, descriptions, limit):
            _ = account_id, descriptions, limit
            latest = transaction.classifications[-1]
            if (
                transaction.deleted_at is None
                and not transaction.is_user_verified
                and latest.review_status == ReviewStatus.PENDING_REVIEW
                and latest.classification_source != ClassificationSource.USER_CORRECTION
            ):
                return [(transaction, "reint.cajero")]
            return []

        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock(side_effect=preview_rows)
        )
        service.transaction_repository.get_bulk_classification_candidates = (
            AsyncMock(side_effect=candidates)
        )
        service.classification_repository.get_latest_for_transaction = (
            AsyncMock(
                side_effect=lambda transaction_id: (
                    transaction.classifications[-1]
                    if transaction_id == transaction.id
                    else None
                )
            )
        )

        first = await service.run(dry_run=False)
        first_event_count = len(transaction.classifications)
        second = await service.run(dry_run=False)

        self.assertEqual(first.concepts[0].applied, 1)
        self.assertEqual(second.concepts[0].correctable, 0)
        self.assertEqual(second.concepts[0].applied, 0)
        self.assertEqual(len(transaction.classifications), first_event_count)
        self.assertEqual(db.commits, 1)

    async def test_apply_rolls_back_the_whole_batch_on_a_correction_failure(self):
        first = _FakeTransaction("REINT.CAJERO")
        second = _FakeTransaction("REINT.CAJERO")
        first_state = (first.category_id, first.is_user_verified, list(first.classifications))
        second_state = (second.category_id, second.is_user_verified, list(second.classifications))
        service, db, _ = self._service([first, second])
        service.transaction_repository.get_bulk_classification_preview_rows = (
            AsyncMock(
                return_value=[
                    self._preview_record("REINT.CAJERO"),
                    self._preview_record("REINT.CAJERO"),
                ]
            )
        )
        service.transaction_repository.get_bulk_classification_candidates = (
            AsyncMock(
                side_effect=[
                    [(first, "reint.cajero"), (second, "reint.cajero")],
                ]
            )
        )

        async def latest_event(transaction_id):
            if transaction_id == second.id:
                raise RuntimeError("Injected correction failure")
            return first.classifications[-1]

        service.classification_repository.get_latest_for_transaction = (
            AsyncMock(side_effect=latest_event)
        )

        with self.assertRaisesRegex(RuntimeError, "Injected correction failure"):
            await service.run(dry_run=False, batch_size=10)

        self.assertEqual(
            (first.category_id, first.is_user_verified, first.classifications),
            first_state,
        )
        self.assertEqual(
            (second.category_id, second.is_user_verified, second.classifications),
            second_state,
        )
        self.assertEqual(db.commits, 0)
        self.assertEqual(len(db.added), 0)
        self.assertEqual(db.rollbacks, 2)

    async def test_batch_query_orders_latest_event_by_created_at_then_id(self):
        statement = TransactionRepository._ranked_classifications().select()
        compiled = str(statement.compile(dialect=postgresql.dialect()))

        self.assertIn(
            "ORDER BY transaction_classifications.created_at DESC, "
            "transaction_classifications.id DESC",
            compiled,
        )

    async def test_account_and_batch_size_are_restricted(self):
        service, db, _ = self._service()

        with self.assertRaisesRegex(ValueError, "approved"):
            await service.run(account_id=uuid4())
        with self.assertRaisesRegex(ValueError, "batch_size"):
            await service.run(batch_size=0)

        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 0)

    async def test_excluded_concepts_do_not_overlap_the_approved_map(self):
        map_keys = {
            service_key.strip().casefold()
            for service_key in SECONDARY_TEST_CORRECTION_MAP
        }
        excluded_keys = {concept.strip().casefold() for concept in EXCLUDED_CONCEPTS}

        self.assertEqual(map_keys & excluded_keys, set())

    async def test_category_repository_filters_inactive_and_deleted_targets(self):
        db = Mock()
        result = Mock()
        result.scalars.return_value.all.return_value = []
        db.execute = AsyncMock(return_value=result)
        repository = CategoryRepository(db)

        await repository.get_active_by_training_labels({"housing"})

        statement = db.execute.await_args.args[0]
        compiled = str(statement.compile(dialect=postgresql.dialect()))
        self.assertIn("categories.is_active IS true", compiled)
        self.assertIn("categories.deleted_at IS NULL", compiled)

    async def test_apply_candidate_query_enforces_required_eligibility_filters(self):
        db = Mock()
        result = Mock()
        result.all.return_value = []
        db.execute = AsyncMock(return_value=result)
        repository = TransactionRepository(db)

        await repository.get_bulk_classification_candidates(
            SECONDARY_TEST_ACCOUNT_ID,
            {"reint.cajero"},
            10,
        )

        statement = db.execute.await_args.args[0]
        compiled = statement.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        params = repr(compiled.params)
        self.assertIn("transactions.deleted_at IS NULL", sql)
        self.assertIn("transactions.is_user_verified IS false", sql)
        self.assertIn("accounts.is_active IS true", sql)
        self.assertIn("FOR UPDATE OF transactions", sql)
        self.assertIn("PENDING_REVIEW", params)
        self.assertIn("NOT_REQUIRED", params)
        self.assertIn("USER_CORRECTION", params)


class ApplyClassificationCorrectionsCliTests(unittest.TestCase):
    def test_defaults_to_dry_run_with_approved_account_and_batch_size(self):
        parser = build_parser()
        args = parser.parse_args([])
        _validate_args(parser, args)

        self.assertFalse(args.apply)
        self.assertFalse(args.dry_run)
        self.assertEqual(args.account_id, SECONDARY_TEST_ACCOUNT_ID)
        self.assertEqual(args.batch_size, 100)

    def test_apply_requires_exact_confirmation(self):
        parser = build_parser()
        args = parser.parse_args(["--apply"])

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                _validate_args(parser, args)

        confirmed = parser.parse_args(
            ["--apply", "--confirm", CONFIRMATION_PHRASE]
        )
        _validate_args(parser, confirmed)

    def test_modes_are_mutually_exclusive_and_confirmation_is_apply_only(self):
        parser = build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["--dry-run", "--apply"])

        args = parser.parse_args(["--dry-run", "--confirm", CONFIRMATION_PHRASE])
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                _validate_args(parser, args)

    def test_cli_rejects_other_accounts_and_nonpositive_batch_sizes(self):
        parser = build_parser()
        args = parser.parse_args(["--account-id", str(uuid4())])
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                _validate_args(parser, args)
            with self.assertRaises(SystemExit):
                parser.parse_args(["--batch-size", "0"])

    def test_cli_accepts_the_historical_approved_account(self):
        parser = build_parser()
        args = parser.parse_args(["--account-id", str(HISTORICAL_TEST_ACCOUNT_ID)])

        _validate_args(parser, args)

        self.assertEqual(args.account_id, HISTORICAL_TEST_ACCOUNT_ID)


if __name__ == "__main__":
    unittest.main()
