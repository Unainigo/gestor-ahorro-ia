import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from app.database.session import AsyncSessionLocal, engine
from app.services.bulk_classification_correction_service import (
    APPROVED_CORRECTION_PLANS,
    SECONDARY_TEST_ACCOUNT_ID,
    BulkClassificationCorrectionService,
)


CONFIRMATION_PHRASE = "APLICAR_CORRECCIONES"


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "value must be an integer"
        ) from error
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be greater than zero")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Preview or apply an approved account correction plan."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview eligible changes without writing (default).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Apply eligible changes; requires the exact confirmation phrase.",
    )
    parser.add_argument(
        "--account-id",
        type=UUID,
        default=SECONDARY_TEST_ACCOUNT_ID,
        help="Select an explicitly approved account correction plan.",
    )
    parser.add_argument(
        "--batch-size",
        type=_positive_int,
        default=100,
        help="Movements per atomic apply batch.",
    )
    parser.add_argument(
        "--confirm",
        help=f"Required with --apply: {CONFIRMATION_PHRASE}.",
    )
    return parser


def _validate_args(
    parser: argparse.ArgumentParser,
    args: argparse.Namespace,
) -> None:
    if args.account_id not in APPROVED_CORRECTION_PLANS:
        parser.error("This tool accepts only explicitly approved accounts.")
    if args.apply and args.confirm != CONFIRMATION_PHRASE:
        parser.error("--apply requires --confirm APLICAR_CORRECCIONES.")
    if not args.apply and args.confirm is not None:
        parser.error("--confirm is only valid with --apply.")


async def _run(args: argparse.Namespace) -> None:
    try:
        async with AsyncSessionLocal() as db:
            service = BulkClassificationCorrectionService(db)
            report = await service.run(
                account_id=args.account_id,
                batch_size=args.batch_size,
                dry_run=not args.apply,
            )
        print(
            json.dumps(
                report.as_dict(),
                indent=2,
                ensure_ascii=False,
            )
        )
    finally:
        await engine.dispose()


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    _validate_args(parser, args)
    if not Path("/.dockerenv").is_file():
        parser.error("Run this administrative tool inside the backend container.")
    asyncio.run(_run(args))


if __name__ == "__main__":
    main()
