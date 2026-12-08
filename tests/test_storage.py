import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.storage.models import SystemMetric


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory(prefix="systemmonitor-test-")
        self.addCleanup(temporary_directory.cleanup)
        self.directory = Path(temporary_directory.name)
        self.database = self.directory / "metrics.db"
        self.url = URL.create("sqlite", database=str(self.database))
        self.environment = os.environ.copy()
        self.environment.pop("PYTHONPATH", None)
        self.environment["DATABASE_URL"] = self.url.render_as_string(hide_password=False)
        self.environment["PYTHONDONTWRITEBYTECODE"] = "1"

    def run_alembic(self, *arguments: str) -> subprocess.CompletedProcess:
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "alembic",
                "-c",
                str(PROJECT_ROOT / "alembic.ini"),
                *arguments,
            ],
            cwd=self.directory,
            env=self.environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def run_python(self, source: str, environment: dict) -> subprocess.CompletedProcess:
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                f"import sys; sys.path.insert(0, {str(PROJECT_ROOT)!r}); {source}",
            ],
            cwd=self.directory,
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def database_engine(self):
        engine = create_engine(self.url)
        self.addCleanup(engine.dispose)
        return engine

    def test_imports_register_models_without_creating_database(self) -> None:
        self.run_python(
            "from src.storage.database import Base; "
            "from src.storage import models; "
            "assert 'system_metrics' in Base.metadata.tables",
            self.environment,
        )
        self.assertFalse(self.database.exists())

    def test_default_database_path_is_independent_of_working_directory(self) -> None:
        environment = self.environment.copy()
        environment.pop("DATABASE_URL")
        result = self.run_python(
            "from src.core.config import Config; print(Config.URL.database)",
            environment,
        )
        self.assertEqual(
            Path(result.stdout.strip()),
            PROJECT_ROOT / "data" / "systemmonitor.db",
        )

    def test_relative_override_is_resolved_against_project_root(self) -> None:
        environment = self.environment.copy()
        environment["DATABASE_URL"] = "sqlite:///data/custom.db"
        result = self.run_python(
            "from src.core.config import Config; print(Config.URL.database)",
            environment,
        )
        self.assertEqual(Path(result.stdout.strip()), PROJECT_ROOT / "data" / "custom.db")

    def test_in_memory_database_url_is_preserved(self) -> None:
        environment = self.environment.copy()
        environment["DATABASE_URL"] = "sqlite:///:memory:"
        result = self.run_python(
            "from src.core.config import Config; print(Config.URL.database)",
            environment,
        )
        self.assertEqual(result.stdout.strip(), ":memory:")

    def test_offline_upgrade_emits_sql_without_creating_database(self) -> None:
        result = self.run_alembic("upgrade", "head", "--sql")
        self.assertIn("CREATE TABLE system_metrics", result.stdout)
        self.assertIn("CREATE INDEX ix_system_metrics_recorded_at", result.stdout)
        self.assertFalse(self.database.exists())

    def test_upgrade_creates_schema_matching_models(self) -> None:
        self.run_alembic("upgrade", "head")
        inspector = inspect(self.database_engine())
        self.assertIn("system_metrics", inspector.get_table_names())
        self.assertEqual(
            {column["name"] for column in inspector.get_columns("system_metrics")},
            {
                "id", "recorded_at", "cpu_percent", "memory_percent", "disk_percent",
                "network_received_bps", "network_sent_bps", "network_interface",
            },
        )
        self.assertEqual(
            {item["name"] for item in inspector.get_check_constraints("system_metrics")},
            {
                "ck_system_metrics_cpu_percent", "ck_system_metrics_memory_percent",
                "ck_system_metrics_disk_percent", "ck_system_metrics_network_received_bps",
                "ck_system_metrics_network_sent_bps",
            },
        )
        self.assertIn("system_alerts", inspector.get_table_names())
        self.run_alembic("check")

    def test_new_migration_preserves_existing_metrics(self) -> None:
        self.run_alembic("upgrade", "0001")
        engine = self.database_engine()
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO system_metrics "
                    "(recorded_at, cpu_percent, memory_percent) "
                    "VALUES ('2026-12-08 12:00:00', 12.5, 43.5)"
                )
            )
        self.run_alembic("upgrade", "head")
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT cpu_percent, memory_percent, disk_percent, "
                    "network_received_bps FROM system_metrics"
                )
            ).one()
            self.assertEqual(tuple(row), (12.5, 43.5, None, None))
        self.run_alembic("downgrade", "0001")
        with engine.connect() as connection:
            self.assertEqual(
                connection.execute(text("SELECT count(*) FROM system_metrics")).scalar(),
                1,
            )

    def test_metric_can_be_saved_and_read(self) -> None:
        self.run_alembic("upgrade", "head")
        sessions = sessionmaker(bind=self.database_engine())
        before = datetime.now(timezone.utc).replace(tzinfo=None)

        with sessions.begin() as session:
            metric = SystemMetric(cpu_percent=12.5, memory_percent=43.5)
            session.add(metric)
            session.flush()
            metric_id = metric.id

        with sessions() as session:
            metric = session.get(SystemMetric, metric_id)
            self.assertIsNotNone(metric)
            self.assertEqual(metric.cpu_percent, 12.5)
            self.assertEqual(metric.memory_percent, 43.5)
            self.assertIsNone(metric.recorded_at.tzinfo)
            self.assertGreaterEqual(metric.recorded_at, before)
            self.assertLessEqual(
                metric.recorded_at,
                datetime.now(timezone.utc).replace(tzinfo=None),
            )

    def test_percentage_limits_are_enforced(self) -> None:
        self.run_alembic("upgrade", "head")
        sessions = sessionmaker(bind=self.database_engine())

        with sessions.begin() as session:
            session.add_all(
                [
                    SystemMetric(cpu_percent=0, memory_percent=100),
                    SystemMetric(cpu_percent=100, memory_percent=0),
                ]
            )

        for field in ("cpu_percent", "memory_percent", "disk_percent"):
            for value in (-1, 101):
                with self.subTest(field=field, value=value):
                    values = {"cpu_percent": 50, "memory_percent": 50, field: value}
                    with self.assertRaises(IntegrityError):
                        with sessions.begin() as session:
                            session.add(SystemMetric(**values))

        with sessions() as session:
            self.assertEqual(len(session.scalars(select(SystemMetric)).all()), 2)

    def test_downgrade_and_upgrade_are_reversible(self) -> None:
        self.run_alembic("upgrade", "head")
        self.run_alembic("downgrade", "base")
        self.assertNotIn(
            "system_metrics",
            inspect(self.database_engine()).get_table_names(),
        )
        self.run_alembic("upgrade", "head")
        self.run_alembic("check")

    def test_database_path_can_contain_a_percent_sign(self) -> None:
        database = self.directory / "metrics%test.db"
        url = URL.create("sqlite", database=str(database))
        self.environment["DATABASE_URL"] = url.render_as_string(hide_password=False)
        self.run_alembic("upgrade", "head")
        self.assertTrue(database.exists())
        self.assertFalse(self.database.exists())


if __name__ == "__main__":
    unittest.main()
