from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from app.api.auth.dependencies import (
    get_current_user,
)
from app.database.session import get_db
from app.models.user import User
from app.schemas.account import (
    AccountCreate,
    AccountResponse,
    AccountUpdate,
)
from app.services.account_service import AccountService

router = APIRouter(
    prefix="/accounts",
    tags=["Accounts"],
)

@router.get(
    "",
    response_model=list[AccountResponse],
)
async def get_accounts(
    current_user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    service = AccountService(db)

    return await service.get_accounts(
        current_user.id
    )

@router.post(
    "",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_account(
    payload: AccountCreate,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    service = AccountService(db)

    return await service.create_account(
        current_user.id,
        payload,
    )

@router.put(
    "/{account_id}",
    response_model=AccountResponse,
)
async def update_account(
    account_id: UUID,
    payload: AccountUpdate,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    service = AccountService(db)

    account = await service.update_account(
        account_id,
        current_user.id,
        payload,
    )

    if not account:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        )

    return account

@router.delete(
    "/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_account(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    service = AccountService(db)

    deleted = await service.delete_account(
        account_id,
        current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        )