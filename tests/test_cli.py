from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.cli import cli


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CommandTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory(prefix="monitor-cli-")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.database = self.directory / "monitor.db"
        self.environment = os.environ.copy()
        self.environment["DATABASE_URL"] = f"sqlite:///{self.database}"
        self.environment["PYTHONDONTWRITEBYTECODE"] = "1"
        self.environment.pop("PYTHONPATH", None)

    def command(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(PROJECT_ROOT / "run.py"), *args],
            cwd=self.directory,
            env=self.environment,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def migrate(self):
        result = subprocess.run(
            [
                sys.executable, "-B", "-m", "alembic", "-c",
                str(PROJECT_ROOT / "alembic.ini"), "upgrade", "head",
            ],
            cwd=self.directory, env=self.environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_help_documents_commands_without_creating_database(self) -> None:
        result = self.command("--help")
        for name in ("monitor", "historico", "relatorio"):
            self.assertIn(name, result.stdout)
        self.assertFalse(self.database.exists())

    def test_history_and_reports_run_outside_project_directory(self) -> None:
        self.migrate()
        result = self.command("historico")
        self.assertIn("Nenhuma amostra", result.stdout)
        for format in ("csv", "html"):
            path = self.directory / f"report.{format}"
            self.command("relatorio", "--formato", format, "--saida", str(path))
            self.assertTrue(path.exists())
        self.command(
            "relatorio", "--formato", "csv",
            "--saida", str(self.directory / "report.csv"), expected=1,
        )

    def test_unmigrated_database_produces_actionable_error_without_traceback(self) -> None:
        result = self.command("historico", expected=1)
        self.assertIn("alembic upgrade head", result.stdout)
        self.assertNotIn("Traceback", result.stdout + result.stderr)
        self.assertFalse((self.directory / "reports").exists())

    def test_invalid_input_is_rejected_before_accessing_database(self) -> None:
        for args in (
            ("monitor", "--intervalo-historico", "0"),
            ("monitor", "--intervalo-historico", "nan"),
            ("historico", "--limite", "0"),
            ("historico", "--inicio", "invalid"),
            ("historico", "--inicio", "2026-12-09", "--fim", "2026-12-08"),
        ):
            with self.subTest(args=args):
                self.command(*args, expected=2)
                self.assertFalse(self.database.exists())
        self.command("monitor", "--aviso-cpu", "95", "--critico-cpu", "90", expected=1)
        self.assertFalse(self.database.exists())

    def test_monitor_defaults_and_custom_thresholds(self) -> None:
        with patch("src.cli.run_monitor", return_value=0) as run:
            self.assertEqual(cli([]), 0)
        rules = run.call_args.args[2]
        self.assertEqual(rules["cpu"].warning, 80)
        self.assertEqual(rules["cpu"].critical, 90)
        self.assertEqual(rules["cpu"].confirmation_seconds, 5)
        self.assertEqual(run.call_args.args[3], 5)

        with patch("src.cli.run_monitor", return_value=0) as run:
            self.assertEqual(cli([
                "--interface", "test0", "--aviso-cpu", "85", "--critico-cpu", "95",
                "--confirmacao", "2", "--intervalo-historico", "10",
            ]), 0)
        collector, _, rules, interval = run.call_args.args
        self.assertEqual(collector.network.interface, "test0")
        self.assertEqual((rules["cpu"].warning, rules["cpu"].critical), (85, 95))
        self.assertEqual(rules["cpu"].confirmation_seconds, 2)
        self.assertEqual(interval, 10)


if __name__ == "__main__":
    unittest.main()
