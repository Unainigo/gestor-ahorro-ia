from pydantic import BaseModel


class ImportResult(BaseModel):
    total_rows: int
    imported_rows: int
    failed_rows: int
    message: str