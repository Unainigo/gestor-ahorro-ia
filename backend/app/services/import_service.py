from pathlib import Path
import csv
import zipfile

import hashlib
from decimal import Decimal
import pandas as pd
from uuid import UUID
from openpyxl.utils.exceptions import InvalidFileException
from xlrd.biffh import XLRDError

from app.schemas.transaction import (
    TransactionCreate,
)
from app.schemas.classification import ClassificationCandidate
from app.services.classification_service import (
    ClassificationService,
)


class ImportFileReadError(Exception):
    pass


class ImportStructureError(Exception):
    def __init__(self, missing_columns: list[str]):
        super().__init__("Invalid import structure")
        self.missing_columns = missing_columns


class ImportService:

    REQUIRED_COLUMNS = [
        "date",
        "description",
        "amount",
    ]

    DATE_COLUMNS = [
        "fecha ejecución",
        "fecha valor",
        "fecha",
        "date",
    ]

    DESCRIPTION_COLUMNS = [
        "descripción",
        "descripcion",
        "concepto",
        "movimiento",
    ]

    AMOUNT_COLUMNS = [
        "importe",
        "amount",
        "valor",
    ]

    DESCRIPTION_PREFIXES = [
    "TJ-",
    ]

    KNOWN_MERCHANTS = {
        "MERCADONA": "MERCADONA",
        "CARREFOUR": "CARREFOUR",
        "ALDI": "ALDI",
        "EROSKI": "EROSKI",
        "BM ": "BM",
        "WARHAMMER": "WARHAMMER",
        "COMICS PAMPLONA": "COMICS PAMPLONA",
        "INSTANT GAMING": "INSTANT GAMING",
        "THATS ENGLISH": "THATS ENGLISH",
        "GREEN STUFF WORLD": "GREEN STUFF WORLD",
    }

    ANONYMIZATION_PREFIXES = [
        "ABONO BIZUM",
        "CARGO BIZUM",
        "TRANSFERENCIA",
        "TRF",
    ]

    def _find_column(
        self,
        columns: list,
        candidates: list,
    ):

        normalized_columns = {
            col.lower().strip(): col
            for col in columns
        }

        for candidate in candidates:

            if candidate in normalized_columns:

                return normalized_columns[
                    candidate
                ]

        return None

    def _generate_transaction_hash(
        self,
        account_id,
        transaction_date,
        description,
        amount,
    ) -> str:

        raw_value = (
            f"{account_id}|"
            f"{transaction_date}|"
            f"{description}|"
            f"{amount}"
        )

        return hashlib.sha256(
            raw_value.encode("utf-8")
        ).hexdigest()

    def _normalize_description(
        self,
        description: str,
    ) -> str:

        normalized = str(
            description
        ).strip()

        for prefix in self.DESCRIPTION_PREFIXES:

            if normalized.upper().startswith(
                prefix.upper()
            ):
                normalized = normalized[
                    len(prefix):
                ].strip()

        normalized = (
            " ".join(
                normalized.split()
            )
        )

        normalized_upper = normalized.upper()

        for merchant in (
            self.KNOWN_MERCHANTS
        ):

            if merchant in normalized_upper:

                return self.KNOWN_MERCHANTS[
                    merchant
                ]

        return normalized

    def _anonymize_description(
        self,
        description: str,
    ) -> str:

        normalized = str(
            description
        ).strip().upper()

        if normalized.startswith(
            "ABONO BIZUM"
        ):
            return (
                "ABONO BIZUM "
                "PERSONA_PRIVADA"
            )

        if normalized.startswith(
            "CARGO BIZUM"
        ):
            return (
                "CARGO BIZUM "
                "PERSONA_PRIVADA"
            )

        if normalized.startswith(
            "TRANSFERENCIA"
        ):
            return (
                "TRANSFERENCIA "
                "PERSONA_PRIVADA"
            )

        if normalized.startswith(
            "TRF"
        ):
            return (
                "TRANSFERENCIA "
                "PERSONA_PRIVADA"
            )

        return description

    def prepare_description(
        self,
        description: str,
    ) -> str:
        normalized_description = self._normalize_description(
            description
        )
        return self._anonymize_description(normalized_description)

    @staticmethod
    def _detect_csv_separator(file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8-sig", newline="") as csv_file:
            header = csv_file.readline()
        return ";" if header.count(";") > header.count(",") else ","

    @staticmethod
    def _normalize_transaction_date(value):
        if pd.isna(value):
            return value
        text = str(value).strip()
        try:
            return pd.to_datetime(text, format="%d/%m/%Y").date()
        except (TypeError, ValueError):
            try:
                return pd.to_datetime(text).date()
            except (TypeError, ValueError):
                return value

    @staticmethod
    def _normalize_amount_value(value):
        if pd.isna(value):
            return value
        text = str(value).strip().replace(" ", "").replace("\u202f", "")
        if "," in text:
            if "." in text:
                if text.rfind(",") > text.rfind("."):
                    text = text.replace(".", "").replace(",", ".")
                else:
                    text = text.replace(",", "")
            else:
                text = text.replace(",", ".")
        return text

    def dataframe_to_transactions(
        self,
        dataframe,
        account_id: UUID,
    ) -> list[tuple[TransactionCreate, ClassificationCandidate]]:

        prepared_rows = []
        for _, row in dataframe.iterrows():
            safe_description = self.prepare_description(
                row["description"]
            )
            prepared_rows.append((row, safe_description))

        classifications = ClassificationService.classify_descriptions(
            [description for _, description in prepared_rows],
            rule_descriptions=[
                row["description"]
                for row, _ in prepared_rows
            ],
        )

        transactions = []
        for (row, safe_description), classification in zip(
            prepared_rows,
            classifications,
            strict=True,
        ):
            transaction_hash = self._generate_transaction_hash(
                account_id,
                row["transaction_date"],
                row["description"],
                row["amount"],
            )
            transaction = TransactionCreate(
                account_id=account_id,
                transaction_date=row[
                    "transaction_date"
                ],
                description=safe_description,
                normalized_description=safe_description,
                amount=row["amount"],
                is_income=row["is_income"],
                external_transaction_id=transaction_hash,
            )

            transactions.append((transaction, classification))

        return transactions

    async def import_transactions(
        self,
        dataframe,
        account_id,
        transaction_service,
    ):

        transactions = self.dataframe_to_transactions(
            dataframe,
            account_id,
        )

        imported = 0

        for transaction, classification in transactions:

            created_transaction = (
                await transaction_service.create_transaction(
                    transaction,
                    classification,
                )
            )

            if created_transaction:
                imported += 1


        return imported

    async def load_file(
        self,
        file_path: str,
    ):

        extension = Path(
            file_path
        ).suffix.lower()

        try:
            if extension == ".csv":
                separator = self._detect_csv_separator(file_path)
                df = pd.read_csv(file_path, sep=separator)
            elif extension == ".xlsx":
                df = pd.read_excel(
                    file_path,
                    engine="openpyxl"
                )
            elif extension == ".xls":
                df = pd.read_excel(
                    file_path,
                    engine="xlrd"
                )
            else:
                raise ImportFileReadError(
                    "Unsupported file format"
                )
        except (
            pd.errors.ParserError,
            pd.errors.EmptyDataError,
            UnicodeDecodeError,
            csv.Error,
            InvalidFileException,
            XLRDError,
            zipfile.BadZipFile,
            OSError,
        ) as error:
            raise ImportFileReadError(
                "File could not be read"
            ) from error

        date_column = self._find_column(
            df.columns.tolist(),
            self.DATE_COLUMNS
        )

        description_column = self._find_column(
            df.columns.tolist(),
            self.DESCRIPTION_COLUMNS
        )

        amount_column = self._find_column(
            df.columns.tolist(),
            self.AMOUNT_COLUMNS
        )

        missing_columns = []
        if not date_column:
            missing_columns.append("Fecha")
        if not description_column:
            missing_columns.append("Concepto")
        if not amount_column:
            missing_columns.append("Importe")
        if missing_columns:
            raise ImportStructureError(missing_columns)

        normalized_df = pd.DataFrame()

        normalized_df["transaction_date"] = (
            df[date_column].map(self._normalize_transaction_date)
        )

        normalized_df["description"] = (
            df[description_column]
        )

        try:
            normalized_df["amount"] = (
                df[amount_column]
                .map(self._normalize_amount_value)
                .astype(float)
            )

            normalized_df["is_income"] = (
                normalized_df["amount"] > 0
            )

            normalized_df["amount"] = (
                normalized_df["amount"]
                .astype(float)
                .abs()
            )
        except (TypeError, ValueError) as error:
            raise ImportStructureError(["Importe"]) from error

        return normalized_df