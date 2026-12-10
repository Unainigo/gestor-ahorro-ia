import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from sqlalchemy.dialects import postgresql

from app.repositories.transaction_repository import TransactionRepository


class ForecastRepositoryTests(unittest.TestCase):
    def test_returns_monthly_aggregates_for_one_non_deleted_account(self):
        account_id = uuid4()
        monthly_row = {
            "month": date(2026, 11, 1),
            "income": Decimal("1000.00"),
            "expenses": Decimal("650.00"),
            "net_cashflow": Decimal("350.00"),
        }
        result = Mock()
        result.mappings.return_value.all.return_value = [monthly_row]
        db = SimpleNamespace(execute=AsyncMock(return_value=result))
        repository = TransactionRepository(db)

        rows = asyncio.run(
            repository.get_monthly_cashflows_by_account(
                account_id,
                date(2026, 12, 1),
            )
        )

        self.assertEqual(rows[0]["month"], date(2026, 11, 1))
        self.assertEqual(rows[0]["income"], Decimal("1000.00"))
        self.assertEqual(rows[0]["expenses"], Decimal("650.00"))
        self.assertEqual(rows[0]["net_cashflow"], Decimal("350.00"))

        statement = db.execute.await_args.args[0]
        sql = str(statement.compile(dialect=postgresql.dialect()))
        self.assertIn("date_trunc", sql)
        self.assertIn("transactions.account_id =", sql)
        self.assertIn("transactions.deleted_at IS NULL", sql)
        self.assertIn("transactions.transaction_date <", sql)


if __name__ == "__main__":
    unittest.main()
