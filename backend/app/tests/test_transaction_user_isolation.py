import asyncio
import unittest
import zipfile
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pandas as pd
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_user
from app.api.dependencies import get_db as auth_get_db
from app.api.transactions import import_routes, routes
from app.core.enums.currency import Currency
from app.database.session import get_db
from app.schemas.transaction import TransactionCreate, TransactionResponse, TransactionUpdate
from app.services.import_service import (
    ImportService,
    ImportFileReadError,
    ImportStructureError,
)
from app.services.transaction_service import TransactionService


def build_transaction_response(account_id):
    return TransactionResponse(
        id=uuid4(),
        account_id=account_id,
        transaction_date=date(2026, 1, 1),
        description="Test transaction",
        amount=Decimal("10.00"),
        currency=Currency.EUR,
        is_income=False,
        is_user_verified=False,
        classifications=[],
    )


class TransactionServiceUserIsolationTests(unittest.TestCase):
    def test_create_requires_owned_active_account_before_balance_change(self):
        account_id = uuid4()
        user_id = uuid4()
        account = SimpleNamespace(
            id=account_id,
            current_balance=Decimal("100.00"),
            is_active=True,
        )
        service = TransactionService(object())
        service.account_repository.get_by_id = AsyncMock(return_value=account)
        service.repository.create = AsyncMock(
            side_effect=lambda transaction: transaction
        )
        payload = TransactionCreate(
            account_id=account_id,
            transaction_date=date(2026, 1, 1),
            description="Test",
            amount=Decimal("25.00"),
        )

        result = asyncio.run(
            service.create_transaction_for_user(payload, user_id)
        )

        self.assertEqual(account.current_balance, Decimal("75.00"))
        self.assertEqual(result.account_id, account_id)
        service.account_repository.get_by_id.assert_awaited_once_with(
            account_id,
            user_id,
        )
        service.repository.create.assert_awaited_once()

    def test_create_rejects_foreign_or_inactive_account_without_writes(self):
        account_id = uuid4()
        user_id = uuid4()
        payload = TransactionCreate(
            account_id=account_id,
            transaction_date=date(2026, 1, 1),
            description="Test",
            amount=Decimal("25.00"),
        )

        for account in (
            None,
            SimpleNamespace(
                id=account_id,
                current_balance=Decimal("100.00"),
                is_active=False,
            ),
        ):
            with self.subTest(account=account):
                service = TransactionService(object())
                service.account_repository.get_by_id = AsyncMock(
                    return_value=account
                )
                service.repository.create = AsyncMock()

                with self.assertRaises(LookupError):
                    asyncio.run(
                        service.create_transaction_for_user(
                            payload,
                            user_id,
                        )
                    )

                service.repository.create.assert_not_awaited()
                if account is not None:
                    self.assertEqual(
                        account.current_balance,
                        Decimal("100.00"),
                    )

    def test_list_requires_owned_non_deleted_account(self):
        account_id = uuid4()
        user_id = uuid4()
        service = TransactionService(object())
        service.account_repository.get_by_id = AsyncMock(return_value=None)
        service.repository.get_all_by_account = AsyncMock()

        with self.assertRaises(LookupError):
            asyncio.run(service.get_transactions(account_id, user_id))

        service.repository.get_all_by_account.assert_not_awaited()

    def test_update_owned_transaction_reverses_and_reapplies_balance(self):
        transaction_id = uuid4()
        account_id = uuid4()
        user_id = uuid4()
        account = SimpleNamespace(current_balance=Decimal("500.00"))
        transaction = SimpleNamespace(
            id=transaction_id,
            account_id=account_id,
            amount=Decimal("50.00"),
            is_income=False,
        )
        service = TransactionService(object())
        service.repository.get_by_id_for_user = AsyncMock(
            return_value=transaction
        )
        service.account_repository.get_by_id = AsyncMock(
            return_value=account
        )
        service.repository.update = AsyncMock(return_value=transaction)

        result = asyncio.run(
            service.update_transaction(
                transaction_id,
                TransactionUpdate(
                    amount=Decimal("75.00"),
                    is_income=True,
                ),
                user_id,
            )
        )

        self.assertIs(result, transaction)
        self.assertEqual(account.current_balance, Decimal("625.00"))
        self.assertEqual(transaction.amount, Decimal("75.00"))
        self.assertTrue(transaction.is_income)
        service.repository.get_by_id_for_user.assert_awaited_once_with(
            transaction_id,
            user_id,
        )

    def test_update_foreign_transaction_does_not_change_balance_or_record(self):
        transaction_id = uuid4()
        user_id = uuid4()
        transaction = SimpleNamespace(
            amount=Decimal("50.00"),
            is_income=False,
        )
        service = TransactionService(object())
        service.repository.get_by_id_for_user = AsyncMock(return_value=None)
        service.account_repository.get_by_id = AsyncMock()
        service.repository.update = AsyncMock()

        result = asyncio.run(
            service.update_transaction(
                transaction_id,
                TransactionUpdate(amount=Decimal("75.00")),
                user_id,
            )
        )

        self.assertIsNone(result)
        self.assertEqual(transaction.amount, Decimal("50.00"))
        service.account_repository.get_by_id.assert_not_awaited()
        service.repository.update.assert_not_awaited()

    def test_delete_owned_transaction_reverses_balance(self):
        transaction_id = uuid4()
        account_id = uuid4()
        user_id = uuid4()
        account = SimpleNamespace(current_balance=Decimal("500.00"))
        transaction = SimpleNamespace(
            id=transaction_id,
            account_id=account_id,
            amount=Decimal("80.00"),
            is_income=False,
        )
        service = TransactionService(object())
        service.repository.get_by_id_for_user = AsyncMock(
            return_value=transaction
        )
        service.account_repository.get_by_id = AsyncMock(
            return_value=account
        )
        service.repository.delete = AsyncMock()

        deleted = asyncio.run(
            service.delete_transaction(transaction_id, user_id)
        )

        self.assertTrue(deleted)
        self.assertEqual(account.current_balance, Decimal("580.00"))
        service.repository.delete.assert_awaited_once_with(transaction)

    def test_delete_foreign_transaction_does_not_change_balance_or_delete(self):
        transaction_id = uuid4()
        user_id = uuid4()
        service = TransactionService(object())
        service.repository.get_by_id_for_user = AsyncMock(return_value=None)
        service.account_repository.get_by_id = AsyncMock()
        service.repository.delete = AsyncMock()

        deleted = asyncio.run(
            service.delete_transaction(transaction_id, user_id)
        )

        self.assertFalse(deleted)
        service.account_repository.get_by_id.assert_not_awaited()
        service.repository.delete.assert_not_awaited()


class TransactionRouteSecurityTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(routes.router, prefix="/api/v1")
        self.app.include_router(import_routes.router, prefix="/api/v1")
        self.app.dependency_overrides[get_db] = lambda: None
        self.app.dependency_overrides[auth_get_db] = lambda: None
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.app.dependency_overrides.clear()

    def _authenticate(self, user_id):
        self.app.dependency_overrides[get_current_user] = lambda: (
            SimpleNamespace(id=user_id)
        )

    def test_crud_and_import_routes_require_authentication(self):
        account_id = uuid4()
        transaction_id = uuid4()
        payload = {
            "account_id": str(account_id),
            "transaction_date": "2026-01-01",
            "description": "Test",
            "amount": "10.00",
        }
        responses = [
            self.client.get(f"/api/v1/transactions/{account_id}"),
            self.client.post("/api/v1/transactions", json=payload),
            self.client.put(
                f"/api/v1/transactions/{transaction_id}",
                json={},
            ),
            self.client.delete(
                f"/api/v1/transactions/{transaction_id}",
            ),
            self.client.post(
                "/api/v1/transactions/import",
                params={"account_id": str(account_id)},
                files={"file": ("transactions.csv", b"data", "text/csv")},
            ),
        ]

        self.assertTrue(
            all(response.status_code in {401, 403} for response in responses)
        )

    def test_routes_pass_authenticated_user_to_user_scoped_service_methods(self):
        user_id = uuid4()
        account_id = uuid4()
        transaction_id = uuid4()
        self._authenticate(user_id)
        response_transaction = build_transaction_response(account_id)
        service = Mock()
        service.get_transactions = AsyncMock(return_value=[])
        service.create_transaction_for_user = AsyncMock(
            return_value=response_transaction
        )
        service.update_transaction = AsyncMock(
            return_value=response_transaction
        )
        service.delete_transaction = AsyncMock(return_value=True)

        with patch(
            "app.api.transactions.routes.TransactionService",
            return_value=service,
        ):
            list_response = self.client.get(
                f"/api/v1/transactions/{account_id}"
            )
            create_response = self.client.post(
                "/api/v1/transactions",
                json={
                    "account_id": str(account_id),
                    "transaction_date": "2026-01-01",
                    "description": "Test",
                    "amount": "10.00",
                },
            )
            update_response = self.client.put(
                f"/api/v1/transactions/{transaction_id}",
                json={"amount": "12.00"},
            )
            delete_response = self.client.delete(
                f"/api/v1/transactions/{transaction_id}"
            )

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(service.get_transactions.await_args.args[1], user_id)
        self.assertEqual(
            service.create_transaction_for_user.await_args.args[1],
            user_id,
        )
        self.assertEqual(service.update_transaction.await_args.args[2], user_id)
        self.assertEqual(service.delete_transaction.await_args.args[1], user_id)

    def test_foreign_resources_use_neutral_404_responses(self):
        user_id = uuid4()
        account_id = uuid4()
        transaction_id = uuid4()
        self._authenticate(user_id)
        service = Mock()
        service.get_transactions = AsyncMock(side_effect=LookupError)
        service.create_transaction_for_user = AsyncMock(
            side_effect=LookupError
        )
        service.update_transaction = AsyncMock(return_value=None)
        service.delete_transaction = AsyncMock(return_value=False)

        with patch(
            "app.api.transactions.routes.TransactionService",
            return_value=service,
        ):
            responses = [
                self.client.get(f"/api/v1/transactions/{account_id}"),
                self.client.post(
                    "/api/v1/transactions",
                    json={
                        "account_id": str(account_id),
                        "transaction_date": "2026-01-01",
                        "description": "Test",
                        "amount": "10.00",
                    },
                ),
                self.client.put(
                    f"/api/v1/transactions/{transaction_id}",
                    json={},
                ),
                self.client.delete(
                    f"/api/v1/transactions/{transaction_id}"
                ),
            ]

        self.assertEqual([response.status_code for response in responses], [404] * 4)
        self.assertEqual(responses[0].json()["detail"], "Account not found")
        self.assertEqual(responses[1].json()["detail"], "Account not found")
        self.assertEqual(responses[2].json()["detail"], "Transaction not found")
        self.assertEqual(responses[3].json()["detail"], "Transaction not found")

    def test_classification_patch_still_passes_authenticated_user(self):
        user_id = uuid4()
        account_id = uuid4()
        transaction_id = uuid4()
        category_id = uuid4()
        self._authenticate(user_id)
        service = Mock()
        service.correct_classification = AsyncMock(
            return_value=build_transaction_response(account_id)
        )

        with patch(
            "app.api.transactions.routes.TransactionService",
            return_value=service,
        ):
            response = self.client.patch(
                f"/api/v1/transactions/{transaction_id}/classification",
                json={"category_id": str(category_id)},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            service.correct_classification.await_args.kwargs["user_id"],
            user_id,
        )

    def test_five_transaction_routes_remain_in_openapi(self):
        paths = self.app.openapi()["paths"]
        expected = {
            "/api/v1/transactions/{account_id}",
            "/api/v1/transactions",
            "/api/v1/transactions/{transaction_id}",
            "/api/v1/transactions/import",
        }

        self.assertTrue(expected.issubset(paths))
        self.assertIn("get", paths["/api/v1/transactions/{account_id}"])
        self.assertIn("post", paths["/api/v1/transactions"])
        self.assertIn("put", paths["/api/v1/transactions/{transaction_id}"])
        self.assertIn("delete", paths["/api/v1/transactions/{transaction_id}"])
        self.assertIn("post", paths["/api/v1/transactions/import"])


class TransactionImportSecurityTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(import_routes.router, prefix="/api/v1")
        self.app.dependency_overrides[get_db] = lambda: None
        self.app.dependency_overrides[auth_get_db] = lambda: None
        self.user_id = uuid4()
        self.account_id = uuid4()
        self.app.dependency_overrides[get_current_user] = lambda: (
            SimpleNamespace(id=self.user_id)
        )
        self.client = TestClient(self.app, raise_server_exceptions=False)

    def tearDown(self):
        self.client.close()
        self.app.dependency_overrides.clear()

    def _upload(self, filename):
        return self.client.post(
            "/api/v1/transactions/import",
            params={"account_id": str(self.account_id)},
            files={"file": (filename, b"csv data", "text/csv")},
        )

    def test_valid_extensions_reach_normal_import_flow(self):
        for filename in ("transactions.csv", "transactions.xls", "transactions.xlsx"):
            with self.subTest(filename=filename):
                transaction_service = Mock()
                transaction_service.ensure_account_access = AsyncMock()
                importer = Mock()
                importer.load_file = AsyncMock(return_value=["row-1"])
                importer.import_transactions = AsyncMock(return_value=1)

                with (
                    patch(
                        "app.api.transactions.import_routes.TransactionService",
                        return_value=transaction_service,
                    ),
                    patch(
                        "app.api.transactions.import_routes.ImportService",
                        return_value=importer,
                    ),
                ):
                    response = self._upload(filename)

                self.assertEqual(response.status_code, 200)
                importer.import_transactions.assert_awaited_once()

    def test_parser_error_returns_safe_bad_request_and_removes_temp_file(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock()
        importer = Mock()
        importer.load_file = AsyncMock(
            side_effect=ImportFileReadError("pandas: /tmp/private.csv")
        )

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService",
                return_value=importer,
            ),
        ):
            response = self._upload("transactions.csv")

        temporary_path = Path(importer.load_file.await_args.args[0])
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("/tmp", response.text)
        self.assertNotIn("pandas", response.text.lower())
        importer.import_transactions.assert_not_called()
        self.assertFalse(temporary_path.exists())

    def test_corrupt_excel_returns_safe_bad_request_and_removes_temp_file(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock()
        importer = Mock()
        importer.load_file = AsyncMock(
            side_effect=ImportFileReadError("BadZipFile: private.xlsx")
        )

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService",
                return_value=importer,
            ),
        ):
            response = self._upload("transactions.xlsx")

        temporary_path = Path(importer.load_file.await_args.args[0])
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("BadZipFile", response.text)
        importer.import_transactions.assert_not_called()
        self.assertFalse(temporary_path.exists())

    def test_missing_columns_return_safe_unprocessable_entity(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock()
        importer = Mock()
        importer.load_file = AsyncMock(
            side_effect=ImportStructureError(["Fecha", "Concepto", "Importe"])
        )

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService",
                return_value=importer,
            ),
        ):
            response = self._upload("transactions.csv")

        temporary_path = Path(importer.load_file.await_args.args[0])
        self.assertEqual(response.status_code, 422)
        self.assertIn("Faltan columnas requeridas", response.json()["detail"])
        importer.import_transactions.assert_not_called()
        self.assertFalse(temporary_path.exists())

    def test_import_service_translates_parser_error(self):
        with (
            patch(
                "app.services.import_service.pd.read_csv",
                side_effect=pd.errors.ParserError("private parser detail"),
            ),
        ):
            with tempfile.NamedTemporaryFile(suffix=".csv") as temporary_file:
                with self.assertRaises(ImportFileReadError):
                    asyncio.run(
                        ImportService().load_file(
                            temporary_file.name
                        )
                    )

    def test_import_service_loads_semicolon_csv_with_ddmmyyyy_date(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv",
            encoding="utf-8",
            newline="",
            delete=False,
        ) as temporary_file:
            temporary_file.write(
                "Concepto;Fecha;Importe;Saldo;;;\n"
                "MERCADONA;08/12/2026;-12,50;100,00;;;\n"
            )
            temporary_path = temporary_file.name

        try:
            dataframe = asyncio.run(
                ImportService().load_file(temporary_path)
            )
            transaction, _ = ImportService().dataframe_to_transactions(
                dataframe,
                uuid4(),
            )[0]
        finally:
            Path(temporary_path).unlink(missing_ok=True)

        self.assertEqual(transaction.description, "MERCADONA")
        self.assertEqual(transaction.transaction_date, date(2026, 12, 8))
        self.assertFalse(transaction.is_income)

    def test_import_service_keeps_comma_csv_compatibility(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv",
            encoding="utf-8",
            newline="",
            delete=False,
        ) as temporary_file:
            temporary_file.write(
                "fecha,concepto,importe\n"
                "2026-12-08,MERCADONA,12.50\n"
            )
            temporary_path = temporary_file.name

        try:
            dataframe = asyncio.run(
                ImportService().load_file(temporary_path)
            )
            transaction, _ = ImportService().dataframe_to_transactions(
                dataframe,
                uuid4(),
            )[0]
        finally:
            Path(temporary_path).unlink(missing_ok=True)

        self.assertEqual(transaction.transaction_date, date(2026, 12, 8))
        self.assertEqual(transaction.description, "MERCADONA")
        self.assertTrue(transaction.is_income)

    def test_import_service_translates_corrupt_excel_error(self):
        with (
            patch(
                "app.services.import_service.pd.read_excel",
                side_effect=zipfile.BadZipFile("private zip detail"),
            ),
        ):
            with tempfile.NamedTemporaryFile(suffix=".xlsx") as temporary_file:
                with self.assertRaises(ImportFileReadError):
                    asyncio.run(
                        ImportService().load_file(
                            temporary_file.name
                        )
                    )

    def test_import_uses_generated_temp_path_and_removes_it_on_success(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock()
        importer = Mock()
        importer.load_file = AsyncMock(return_value=["row-1", "row-2"])
        importer.import_transactions = AsyncMock(return_value=2)

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService",
                return_value=importer,
            ),
        ):
            response = self._upload(r"..\..\attacker\transactions.CSV")

        temporary_path = Path(importer.load_file.await_args.args[0])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["imported_rows"], 2)
        self.assertEqual(temporary_path.suffix, ".csv")
        self.assertNotIn("attacker", temporary_path.name.lower())
        self.assertFalse(temporary_path.exists())
        transaction_service.ensure_account_access.assert_awaited_once_with(
            self.account_id,
            self.user_id,
        )

    def test_foreign_account_is_rejected_before_temp_file_or_processing(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock(
            side_effect=LookupError
        )

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService"
            ) as import_service,
            patch(
                "app.api.transactions.import_routes.NamedTemporaryFile"
            ) as named_temporary_file,
        ):
            response = self._upload("transactions.csv")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Account not found")
        import_service.assert_not_called()
        named_temporary_file.assert_not_called()

    def test_unsupported_extension_is_rejected(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock()

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService"
            ) as import_service,
            patch(
                "app.api.transactions.import_routes.NamedTemporaryFile"
            ) as named_temporary_file,
        ):
            response = self._upload("transactions.txt")

        self.assertEqual(response.status_code, 400)
        import_service.assert_not_called()
        named_temporary_file.assert_not_called()

    def test_temporary_file_is_removed_when_import_processing_fails(self):
        transaction_service = Mock()
        transaction_service.ensure_account_access = AsyncMock()
        importer = Mock()
        importer.load_file = AsyncMock(side_effect=RuntimeError("load failed"))

        with (
            patch(
                "app.api.transactions.import_routes.TransactionService",
                return_value=transaction_service,
            ),
            patch(
                "app.api.transactions.import_routes.ImportService",
                return_value=importer,
            ),
        ):
            response = self._upload("transactions.xlsx")

        temporary_path = Path(importer.load_file.await_args.args[0])
        self.assertEqual(response.status_code, 500)
        self.assertFalse(temporary_path.exists())


if __name__ == "__main__":
    unittest.main()
