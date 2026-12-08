import argparse
from datetime import datetime
from pathlib import Path
import unittest

from src.utils.utils import _date, _parser, _positive


class CliUtilsTests(unittest.TestCase):
    def test_positive_accepts_finite_positive_numbers(self) -> None:
        for value, expected in (("1", 1.0), ("0.25", 0.25), ("1e-3", 0.001)):
            with self.subTest(value=value):
                self.assertEqual(_positive(value), expected)

    def test_positive_rejects_zero_negative_nonfinite_and_invalid_values(self) -> None:
        for value in ("0", "-1", "nan", "inf", "-inf", "abc", ""):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                _positive(value)

    def test_date_converts_iso_values_to_naive_utc(self) -> None:
        for value, expected in (
            ("2026-12-08", datetime(2026, 12, 8)),
            ("2026-12-08T12:00:00Z", datetime(2026, 12, 8, 12)),
            ("2026-12-08T09:00:00-03:00", datetime(2026, 12, 8, 12)),
        ):
            with self.subTest(value=value):
                parsed = _date(value)
                self.assertEqual(parsed, expected)
                self.assertIsNone(parsed.tzinfo)

    def test_date_rejects_invalid_input_as_argument_error(self) -> None:
        for value in ("invalid", "", "2026-13-01"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                _date(value)

    def test_parser_preserves_monitor_defaults(self) -> None:
        options = _parser().parse_args(["monitor"])
        self.assertEqual(options.command, "monitor")
        self.assertIsNone(options.interface)
        self.assertEqual(options.intervalo_historico, 5.0)
        self.assertEqual(options.confirmacao, 5.0)
        self.assertEqual(options.margem_recuperacao, 5.0)
        for name in ("cpu", "ram", "disco"):
            self.assertEqual(getattr(options, f"aviso_{name}"), 80.0)
            self.assertEqual(getattr(options, f"critico_{name}"), 90.0)

    def test_parser_converts_history_and_report_options(self) -> None:
        parser = _parser()
        history = parser.parse_args(
            ["historico", "--inicio", "2026-12-08T09:00:00-03:00", "--limite", "10"]
        )
        self.assertEqual(history.inicio, datetime(2026, 12, 8, 12))
        self.assertEqual(history.limite, 10)
        report = parser.parse_args(
            ["relatorio", "--formato", "csv", "--saida", "reports/example.csv"]
        )
        self.assertEqual(report.formato, "csv")
        self.assertEqual(report.saida, Path("reports/example.csv"))


if __name__ == "__main__":
    unittest.main()
