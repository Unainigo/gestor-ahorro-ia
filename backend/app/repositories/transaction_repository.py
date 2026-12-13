from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import and_
from sqlalchemy import case
from sqlalchemy import Date
from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import joinedload
from sqlalchemy.orm import selectinload

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.currency import Currency
from app.core.enums.review_status import ReviewStatus
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.transaction_classification import TransactionClassification


class TransactionRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        transaction: Transaction,
    ) -> Transaction:

        self.db.add(transaction)

        await self.db.commit()
        persisted = await self.get_by_id(transaction.id)
        if persisted is None:
            raise RuntimeError("Created transaction could not be reloaded")
        return persisted

    async def get_by_id(
        self,
        transaction_id: UUID,
    ) -> Transaction | None:

        query = (
            select(Transaction)
            .options(
                selectinload(Transaction.classifications).joinedload(
                    TransactionClassification.predicted_category
                )
            )
            .where(
                Transaction.id == transaction_id,
                Transaction.deleted_at.is_(None)
            )
        )

        result = await self.db.execute(query)

        return result.scalar_one_or_none()

    async def get_by_id_for_user(
        self,
        transaction_id: UUID,
        user_id: UUID,
    ) -> Transaction | None:
        query = (
            select(Transaction)
            .join(Account, Transaction.account_id == Account.id)
            .options(
                selectinload(Transaction.classifications).joinedload(
                    TransactionClassification.predicted_category
                )
            )
            .where(
                Transaction.id == transaction_id,
                Transaction.deleted_at.is_(None),
                Account.user_id == user_id,
                Account.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_id_for_update(
        self,
        transaction_id: UUID,
    ) -> Transaction | None:
        query = (
            select(Transaction)
            .options(
                selectinload(Transaction.classifications).joinedload(
                    TransactionClassification.predicted_category
                )
            )
            .where(
                Transaction.id == transaction_id,
                Transaction.deleted_at.is_(None),
            )
            .with_for_update(of=Transaction)
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_external_id(
        self,
        external_transaction_id: str,
    ) -> Transaction | None:

        query = (
            select(Transaction)
            .where(
                Transaction.external_transaction_id
                == external_transaction_id,
                Transaction.deleted_at.is_(None)
            )
        )

        result = await self.db.execute(
            query
        )

        return result.scalar_one_or_none()

    async def get_uncategorized_without_classifications(
        self,
        *,
        limit: int,
        cursor: tuple[datetime, UUID] | None = None,
        for_update: bool = False,
    ) -> list[Transaction]:
        has_classifications = (
            select(TransactionClassification.id)
            .where(
                TransactionClassification.transaction_id
                == Transaction.id
            )
            .exists()
        )
        query = (
            select(Transaction)
            .where(
                Transaction.deleted_at.is_(None),
                Transaction.category_id.is_(None),
                Transaction.is_user_verified.is_(False),
                func.length(func.trim(Transaction.description)) > 0,
                ~has_classifications,
            )
            .order_by(Transaction.created_at, Transaction.id)
            .limit(limit)
        )

        if cursor is not None:
            cursor_created_at, cursor_id = cursor
            query = query.where(
                or_(
                    Transaction.created_at > cursor_created_at,
                    and_(
                        Transaction.created_at == cursor_created_at,
                        Transaction.id > cursor_id,
                    ),
                )
            )

        if for_update:
            query = query.with_for_update()

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_all_by_account(
        self,
        account_id: UUID,
    ) -> list[Transaction]:

        query = (
            select(Transaction)
            .options(
                selectinload(Transaction.classifications).joinedload(
                    TransactionClassification.predicted_category
                )
            )
            .where(
                Transaction.account_id == account_id,
                Transaction.deleted_at.is_(None)
            )
        )

        result = await self.db.execute(query)

        return list(
            result.scalars().all()
        )

    @staticmethod
    def _ranked_classifications():
        return (
            select(
                TransactionClassification.transaction_id.label(
                    "transaction_id"
                ),
                TransactionClassification.review_status.label(
                    "review_status"
                ),
                TransactionClassification.classification_source.label(
                    "classification_source"
                ),
                func.row_number()
                .over(
                    partition_by=TransactionClassification.transaction_id,
                    order_by=(
                        TransactionClassification.created_at.desc(),
                        TransactionClassification.id.desc(),
                    ),
                )
                .label("event_rank"),
            )
            .subquery("ranked_transaction_classifications")
        )

    async def get_bulk_classification_preview_rows(
        self,
        account_id: UUID,
        normalized_descriptions: set[str],
    ) -> list[
        tuple[
            UUID,
            datetime | None,
            str | None,
            bool,
            ReviewStatus | None,
            ClassificationSource | None,
        ]
    ]:
        if not normalized_descriptions:
            return []

        ranked_classifications = self._ranked_classifications()
        query = (
            select(
                Transaction.account_id,
                Transaction.deleted_at,
                Transaction.normalized_description,
                Transaction.is_user_verified,
                ranked_classifications.c.review_status,
                ranked_classifications.c.classification_source,
            )
            .join(Account, Account.id == Transaction.account_id)
            .outerjoin(
                ranked_classifications,
                and_(
                    ranked_classifications.c.transaction_id == Transaction.id,
                    ranked_classifications.c.event_rank == 1,
                ),
            )
            .where(
                Account.id == account_id,
                Account.is_active.is_(True),
                Account.deleted_at.is_(None),
                Transaction.account_id == account_id,
                Transaction.deleted_at.is_(None),
                func.lower(func.trim(Transaction.normalized_description)).in_(
                    normalized_descriptions
                ),
            )
        )
        result = await self.db.execute(query)
        return [tuple(row) for row in result.all()]

    async def get_bulk_classification_candidates(
        self,
        account_id: UUID,
        normalized_descriptions: set[str],
        limit: int,
    ) -> list[tuple[Transaction, str]]:
        if not normalized_descriptions:
            return []

        ranked_classifications = self._ranked_classifications()
        normalized_column = func.lower(
            func.trim(Transaction.normalized_description)
        )
        query = (
            select(
                Transaction,
                normalized_column.label("matched_concept"),
            )
            .options(
                selectinload(Transaction.classifications).joinedload(
                    TransactionClassification.predicted_category
                )
            )
            .join(Account, Account.id == Transaction.account_id)
            .join(
                ranked_classifications,
                and_(
                    ranked_classifications.c.transaction_id == Transaction.id,
                    ranked_classifications.c.event_rank == 1,
                ),
            )
            .where(
                Account.id == account_id,
                Account.is_active.is_(True),
                Account.deleted_at.is_(None),
                Transaction.account_id == account_id,
                Transaction.deleted_at.is_(None),
                Transaction.is_user_verified.is_(False),
                normalized_column.in_(normalized_descriptions),
                ranked_classifications.c.review_status.in_(
                    (
                        ReviewStatus.PENDING_REVIEW,
                        ReviewStatus.NOT_REQUIRED,
                    )
                ),
                ranked_classifications.c.classification_source
                != ClassificationSource.USER_CORRECTION,
            )
            .order_by(normalized_column, Transaction.id)
            .limit(limit)
            .with_for_update(of=Transaction)
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(query)
        return [
            (transaction, matched_concept)
            for transaction, matched_concept in result.all()
        ]

    async def get_manual_intervention_metrics(
        self,
        user_id: UUID,
    ) -> RowMapping:
        ranked_classifications = self._ranked_classifications()
        latest_source = ranked_classifications.c.classification_source
        latest_status = ranked_classifications.c.review_status
        automatic_condition = latest_source.in_(
            (
                ClassificationSource.RULE_ENGINE,
                ClassificationSource.ML_MODEL,
            )
        )
        intervention_condition = or_(
            latest_status == ReviewStatus.PENDING_REVIEW,
            latest_source == ClassificationSource.USER_CORRECTION,
        )
        query = (
            select(
                func.count(Transaction.id).label("imported_movements"),
                func.coalesce(
                    func.sum(case((automatic_condition, 1), else_=0)),
                    0,
                ).label("automatically_classified_movements"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                latest_status == ReviewStatus.PENDING_REVIEW,
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("pending_review_movements"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                latest_source
                                == ClassificationSource.USER_CORRECTION,
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("manually_corrected_movements"),
                func.coalesce(
                    func.sum(
                        case((intervention_condition, 1), else_=0)
                    ),
                    0,
                ).label("manual_intervention_movements"),
            )
            .select_from(Transaction)
            .join(Account, Account.id == Transaction.account_id)
            .outerjoin(
                ranked_classifications,
                and_(
                    ranked_classifications.c.transaction_id == Transaction.id,
                    ranked_classifications.c.event_rank == 1,
                ),
            )
            .where(
                Account.user_id == user_id,
                Account.deleted_at.is_(None),
                Transaction.deleted_at.is_(None),
                Transaction.external_transaction_id.is_not(None),
            )
        )
        result = await self.db.execute(query)
        return result.mappings().one()

    async def get_monthly_cashflows_by_account(
        self,
        account_id: UUID,
        before_date: date,
    ) -> list[RowMapping]:
        month = func.date_trunc(
            "month",
            Transaction.transaction_date,
        ).cast(Date).label("month")
        income = func.coalesce(
            func.sum(
                case(
                    (
                        Transaction.is_income.is_(True),
                        Transaction.amount,
                    ),
                    else_=0,
                )
            ),
            0,
        )
        expenses = func.coalesce(
            func.sum(
                case(
                    (
                        Transaction.is_income.is_(False),
                        Transaction.amount,
                    ),
                    else_=0,
                )
            ),
            0,
        )

        query = (
            select(
                month,
                income.label("income"),
                expenses.label("expenses"),
                (income - expenses).label("net_cashflow"),
            )
            .where(
                Transaction.account_id == account_id,
                Transaction.deleted_at.is_(None),
                Transaction.transaction_date < before_date,
            )
            .group_by(month)
            .order_by(month)
        )
        result = await self.db.execute(query)
        return list(result.mappings().all())

    async def get_recommendation_latest_month_by_currency(
        self,
        user_id: UUID,
    ) -> list[RowMapping]:
        query = (
            select(
                Account.currency.label("currency"),
                func.max(Transaction.transaction_date).label("latest_date"),
            )
            .join(Transaction, Transaction.account_id == Account.id)
            .where(
                Account.user_id == user_id,
                Account.is_active.is_(True),
                Account.deleted_at.is_(None),
                Transaction.deleted_at.is_(None),
            )
            .group_by(Account.currency)
        )
        result = await self.db.execute(query)
        return list(result.mappings().all())

    async def get_recommendation_aggregates(
        self,
        user_id: UUID,
        windows: dict[Currency, tuple[date, date]],
    ) -> list[RowMapping]:
        if not windows:
            return []

        window_conditions = [
            and_(
                Account.currency == currency,
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date <= end_date,
            )
            for currency, (start_date, end_date) in windows.items()
        ]
        categorized_condition = Transaction.category_id.is_not(None)
        categorized_expense_condition = and_(
            Transaction.is_income.is_(False),
            categorized_condition,
        )
        query = (
            select(
                Account.currency.label("currency"),
                Transaction.category_id.label("category_id"),
                Category.training_label.label("training_label"),
                Category.name.label("name"),
                Category.category_type.label("category_type"),
                Category.ine_code.label("ine_code"),
                Category.ine_name.label("ine_name"),
                func.count(Transaction.id).label("total_movements"),
                func.sum(
                    case(
                        (categorized_condition, 1),
                        else_=0,
                    )
                ).label("categorized_movements"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                Transaction.is_income.is_(True),
                                Transaction.amount,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("total_income"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                Transaction.is_income.is_(False),
                                Transaction.amount,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("total_expenses"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                categorized_expense_condition,
                                Transaction.amount,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("categorized_expenses"),
                func.sum(
                    case(
                        (categorized_expense_condition, 1),
                        else_=0,
                    )
                ).label("category_movement_count"),
            )
            .join(Account, Account.id == Transaction.account_id)
            .outerjoin(Category, Category.id == Transaction.category_id)
            .where(
                Account.user_id == user_id,
                Account.is_active.is_(True),
                Account.deleted_at.is_(None),
                Transaction.deleted_at.is_(None),
                or_(*window_conditions),
            )
            .group_by(
                Account.currency,
                Transaction.category_id,
                Category.training_label,
                Category.name,
                Category.category_type,
                Category.ine_code,
                Category.ine_name,
            )
        )
        result = await self.db.execute(query)
        return list(result.mappings().all())

    async def update(
        self,
        transaction: Transaction,
    ) -> Transaction:

        await self.db.commit()
        persisted = await self.get_by_id(transaction.id)
        if persisted is None:
            raise RuntimeError("Updated transaction could not be reloaded")
        return persisted

    async def delete(
        self,
        transaction: Transaction,
    ) -> None:

        transaction.deleted_at = datetime.now(
            UTC
        )

        await self.db.commit()