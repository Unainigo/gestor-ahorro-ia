import unittest

from app.scripts.reclassify_uncategorized import build_parser


class ReclassifyUncategorizedScriptTests(unittest.TestCase):
    def test_defaults_to_dry_run_and_uses_a_bounded_batch(self):
        args = build_parser().parse_args([])

        self.assertFalse(args.apply)
        self.assertEqual(args.batch_size, 500)
        self.assertIsNone(args.max_transactions)
        self.assertEqual(args.exclude_label, [])

    def test_accepts_apply_limit_and_additional_exclusions(self):
        args = build_parser().parse_args(
            [
                "--apply",
                "--batch-size",
                "100",
                "--max-transactions",
                "500",
                "--exclude-label",
                "other",
            ]
        )

        self.assertTrue(args.apply)
        self.assertEqual(args.batch_size, 100)
        self.assertEqual(args.max_transactions, 500)
        self.assertEqual(args.exclude_label, ["other"])

    def test_rejects_conflicting_modes(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["--dry-run", "--apply"])

    def test_rejects_non_positive_limits(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["--batch-size", "0"])

        with self.assertRaises(SystemExit):
            build_parser().parse_args(["--max-transactions", "-1"])


if __name__ == "__main__":
    unittest.main()
