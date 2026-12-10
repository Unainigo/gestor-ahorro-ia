from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from app.services.import_service import (
    ImportService,
    ImportFileReadError,
    ImportStructureError,
)

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    UploadFile,
)

from uuid import UUID

from fastapi import Depends
from pydantic import ValidationError

from app.database.session import get_db
from app.api.auth.dependencies import get_current_user
from app.models.user import User

from app.services.transaction_service import (
    TransactionService,
)

from app.schemas.import_schema import (
    ImportResult,
)

router = APIRouter(
    prefix="/transactions/import",
    tags=["Transaction Import"],
)


@router.post(
    "",
    response_model=ImportResult,
)
async def import_transactions(
    account_id: UUID,
    file: UploadFile = File(...),
    db=Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    transaction_service = (
        TransactionService(db)
    )
    try:
        await transaction_service.ensure_account_access(
            account_id,
            current_user.id,
        )
    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        ) from error

    original_filename = (file.filename or "").replace("\\", "/")
    safe_filename = original_filename.rsplit("/", 1)[-1]
    extension = PurePosixPath(safe_filename).suffix.lower()
    if extension not in {".csv", ".xls", ".xlsx"}:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension",
        )

    display_filename = "".join(
        character for character in safe_filename if character.isprintable()
    )[:255] or "uploaded file"
    contents = await file.read()
    temp_path: Path | None = None

    try:
        with NamedTemporaryFile(
            suffix=extension,
            delete=False,
        ) as temporary_file:
            temp_path = Path(temporary_file.name)
            temporary_file.write(contents)

        service = ImportService()
        try:
            dataframe = await service.load_file(str(temp_path))
            imported = await service.import_transactions(
                dataframe,
                account_id,
                transaction_service,
            )
        except ImportFileReadError as error:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No se pudo leer el archivo. Comprueba que sea "
                    "un CSV, XLS o XLSX válido."
                ),
            ) from error
        except ImportStructureError as error:
            missing = ", ".join(error.missing_columns)
            raise HTTPException(
                status_code=422,
                detail=(
                    "Faltan columnas requeridas: "
                    f"{missing}."
                ),
            ) from error
        except ValidationError as error:
            raise HTTPException(
                status_code=422,
                detail=(
                    "El archivo no contiene la estructura de datos "
                    "esperada."
                ),
            ) from error

        return ImportResult(
            total_rows=len(dataframe),
            imported_rows=imported,
            failed_rows=0,
            message=f"File loaded successfully: {display_filename}",
        )
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)