from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from app.database.session import get_db
from app.api.auth.dependencies import get_current_user

from app.models.user import User
from app.schemas.classification import ClassificationCorrectionRequest
from app.schemas.transaction import (
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
)

from app.services.transaction_service import (
    TransactionService,
)


router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"],
)


@router.get(
    "/{account_id}",
    response_model=list[TransactionResponse],
)
async def get_transactions(
    account_id: UUID,
    db=Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    service = TransactionService(db)

    try:
        return await service.get_transactions(
            account_id,
            current_user.id,
        )
    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        ) from error


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_transaction(
    payload: TransactionCreate,
    db=Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    service = TransactionService(db)

    try:
        return await service.create_transaction_for_user(
            payload,
            current_user.id,
        )
    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        ) from error


@router.put(
    "/{transaction_id}",
    response_model=TransactionResponse,
)
async def update_transaction(
    transaction_id: UUID,
    payload: TransactionUpdate,
    db=Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    service = TransactionService(db)

    transaction = await service.update_transaction(
        transaction_id,
        payload,
        current_user.id,
    )

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )

    return transaction


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_transaction(
    transaction_id: UUID,
    db=Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    service = TransactionService(db)

    deleted = await service.delete_transaction(
        transaction_id,
        current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )


@router.patch(
    "/{transaction_id}/classification",
    response_model=TransactionResponse,
)
async def correct_transaction_classification(
    transaction_id: UUID,
    payload: ClassificationCorrectionRequest,
    db=Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = TransactionService(db)
    try:
        return await service.correct_classification(
            transaction_id=transaction_id,
            category_id=payload.category_id,
            user_id=current_user.id,
            reason=payload.reason,
        )
    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error