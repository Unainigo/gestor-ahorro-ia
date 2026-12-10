from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.transaction_classification import TransactionClassification
from app.repositories.account_repository import AccountRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_classification_repository import (
    TransactionClassificationRepository,
)
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.classification import ClassificationCandidate
from app.schemas.transaction import TransactionCreate, TransactionUpdate


class TransactionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = TransactionRepository(db)
        self.account_repository = AccountRepository(db)
        self.category_repository = CategoryRepository(db)
        self.classification_repository = (
            TransactionClassificationRepository(db)
        )

    async def create_transaction(
        self,
        data: TransactionCreate,
        classification: ClassificationCandidate | None = None,
    ) -> Transaction | None:
        account = await self._get_account(data.account_id)
        if account is None:
            raise ValueError("Account not found")

        return await self._create_transaction_with_account(
            data,
            account,
            classification,
        )

    async def create_transaction_for_user(
        self,
        data: TransactionCreate,
        user_id: UUID,
        classification: ClassificationCandidate | None = None,
    ) -> Transaction | None:
        account = await self.ensure_account_access(
            data.account_id,
            user_id,
            require_active=True,
        )

        return await self._create_transaction_with_account(
            data,
            account,
            classification,
        )

    async def _create_transaction_with_account(
        self,
        data: TransactionCreate,
        account: Account,
        classification: ClassificationCandidate | None,
    ) -> Transaction | None:
        if data.external_transaction_id:
            existing_transaction = (
                await self.repository.get_by_external_id(
                    data.external_transaction_id
                )
            )
            if existing_transaction:
                return None

        if data.is_income:
            account.current_balance += data.amount
        else:
            account.current_balance -= data.amount

        transaction = Transaction(
            account_id=data.account_id,
            transaction_date=data.transaction_date,
            description=data.description,
            normalized_description=data.normalized_description,
            amount=data.amount,
            currency=data.currency,
            is_income=data.is_income,
            notes=data.notes,
            external_transaction_id=data.external_transaction_id,
        )

        if classification is not None:
            category = (
                await self.category_repository.get_by_training_label(
                    classification.category_label
                )
            )
            if category is None:
                raise ValueError(
                    "Classification category is not configured: "
                    f"{classification.category_label}"
                )

            transaction.category_id = category.id
            event = TransactionClassification(
                predicted_category_id=category.id,
                model_id=classification.model_id,
                classification_source=classification.classification_source,
                confidence_score=Decimal(classification.confidence_score),
                review_status=classification.review_status,
            )
            transaction.classifications.append(event)
            self.classification_repository.add(event)

        return await self.repository.create(transaction)

    async def get_transactions(
        self,
        account_id: UUID,
        user_id: UUID,
    ) -> list[Transaction]:
        await self.ensure_account_access(account_id, user_id)
        return await self.repository.get_all_by_account(account_id)

    async def ensure_account_access(
        self,
        account_id: UUID,
        user_id: UUID,
        *,
        require_active: bool = False,
    ) -> Account:
        account = await self.account_repository.get_by_id(
            account_id,
            user_id,
        )
        if account is None or (require_active and not account.is_active):
            raise LookupError("Account not found")
        return account

    async def _get_account(
        self,
        account_id: UUID,
    ) -> Account | None:
        query = select(Account).where(
            Account.id == account_id,
            Account.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def correct_classification(
        self,
        transaction_id: UUID,
        category_id: UUID,
        user_id: UUID,
        reason: str | None = None,
    ) -> Transaction:
        transaction = await self.repository.get_by_id_for_update(
            transaction_id
        )
        if transaction is None:
            raise LookupError("Transaction not found")

        account = await self._get_account(transaction.account_id)
        if account is None or account.user_id != user_id:
            raise LookupError("Transaction not found")

        category = await self.category_repository.get_by_id(category_id)
        if category is None:
            raise ValueError("Active category not found")

        previous_event = (
            await self.classification_repository.get_latest_for_transaction(
                transaction_id
            )
        )
        self._apply_classification_correction(
            transaction=transaction,
            category=category,
            user_id=user_id,
            previous_event=previous_event,
            reason=reason,
        )

        updated = await self.repository.update(transaction)
        if updated is None:
            raise RuntimeError("Corrected transaction could not be reloaded")
        return updated

    def _apply_classification_correction(
        self,
        *,
        transaction: Transaction,
        category: Category,
        user_id: UUID,
        previous_event: TransactionClassification | None,
        reason: str | None,
    ) -> None:
        event = TransactionClassification(
            predicted_category_id=category.id,
            model_id=None,
            classification_source=ClassificationSource.USER_CORRECTION,
            confidence_score=None,
            review_status=ReviewStatus.REVIEWED,
            corrected_by_user_id=user_id,
            correction_reason=reason,
            previous_classification_id=(
                previous_event.id if previous_event else None
            ),
        )
        transaction.category_id = category.id
        transaction.is_user_verified = True
        transaction.classifications.append(event)
        self.classification_repository.add(event)

    async def update_transaction(
        self,
        transaction_id: UUID,
        data: TransactionUpdate,
        user_id: UUID,
    ) -> Transaction | None:
        transaction = await self.repository.get_by_id_for_user(
            transaction_id,
            user_id,
        )
        if transaction is None:
            return None

        account = await self.account_repository.get_by_id(
            transaction.account_id,
            user_id,
        )
        if account is None:
            return None

        if transaction.is_income:
            account.current_balance -= transaction.amount
        else:
            account.current_balance += transaction.amount

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(transaction, field, value)

        if transaction.is_income:
            account.current_balance += transaction.amount
        else:
            account.current_balance -= transaction.amount

        return await self.repository.update(transaction)

    async def delete_transaction(
        self,
        transaction_id: UUID,
        user_id: UUID,
    ) -> bool:
        transaction = await self.repository.get_by_id_for_user(
            transaction_id,
            user_id,
        )
        if transaction is None:
            return False

        account = await self.account_repository.get_by_id(
            transaction.account_id,
            user_id,
        )
        if account is None:
            return False

        if transaction.is_income:
            account.current_balance -= transaction.amount
        else:
            account.current_balance += transaction.amount

        await self.repository.delete(transaction)
        return True
