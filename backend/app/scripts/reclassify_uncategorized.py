import argparse
import asyncio
import json

from app.database.session import AsyncSessionLocal, engine
from app.services.historical_reclassification_service import (
    DEFAULT_EXCLUDED_LABELS,
    HistoricalReclassificationService,
)


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "value must be an integer"
        ) from error
    if parsed <= 0:
        raise argparse.ArgumentTypeError(
            "value must be greater than zero"
        )
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Reclassify active transactions without a category or "
            "classification event."
        )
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
        help="Persist eligible categories and classification events.",
    )
    parser.add_argument(
        "--batch-size",
        type=_positive_int,
        default=500,
        help="Rows scanned per batch (default: 500).",
    )
    parser.add_argument(
        "--max-transactions",
        type=_positive_int,
        help="Maximum rows scanned, useful for a pilot run.",
    )
    parser.add_argument(
        "--exclude-label",
        action="append",
        default=[],
        metavar="LABEL",
        help=(
            "Additional training label to exclude. 'transfer' is "
            "excluded by default and cannot be re-enabled by this option."
        ),
    )
    return parser


async def _run(args: argparse.Namespace) -> None:
    excluded_labels = set(DEFAULT_EXCLUDED_LABELS)
    excluded_labels.update(args.exclude_label)
    dry_run = not args.apply

    try:
        async with AsyncSessionLocal() as db:
            service = HistoricalReclassificationService(db)
            stats = await service.run(
                dry_run=dry_run,
                batch_size=args.batch_size,
                max_transactions=args.max_transactions,
                exclude_labels=excluded_labels,
            )
        print(
            json.dumps(
                stats.as_dict(dry_run=dry_run),
                indent=2,
                ensure_ascii=False,
            )
        )
    finally:
        await engine.dispose()


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    asyncio.run(_run(args))


if __name__ == "__main__":
    main()
