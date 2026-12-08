from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import csv
import tempfile
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from src.monitors.network import NetworkRates
from src.services.alerts import AlertEvent
from src.services.collector import MetricSnapshot
from src.services.reports import ReportService
from src.storage.database import Base
from src.storage.history import HistoryRepository
from src.utils.colors import COLORS
from src.utils.dates import as_utc


START = datetime(2026, 12, 8, 12)


def sample(seconds: int, cpu: float = 20) -> MetricSnapshot:
    return MetricSnapshot(
        recorded_at=START + timedelta(seconds=seconds),
        sampled_at=float(seconds),
        cpu_percent=cpu,
        memory_percent=40,
        disk_percent=60,
        network=NetworkRates("eth0", received=1024, sent=2048),
    )


def event(seconds: int, level="warning", previous="normal") -> AlertEvent:
    return AlertEvent(
        component="cpu", level=level, previous_level=previous,
        value=85 if level == "warning" else 95 if level == "critical" else 20,
        threshold=80 if level == "warning" else 90 if level == "critical" else 75,
        recorded_at=START + timedelta(seconds=seconds),
    )


class HistoryAndReportsTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory(prefix="monitor-reports-")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.sessions = sessionmaker(bind=engine)
        self.repository = HistoryRepository(self.sessions)
        self.reports = ReportService(self.repository)

    def test_persists_all_metrics_and_alerts_without_duplicate_events(self) -> None:
        alert = event(0)
        self.repository.save(sample(0, 37.5), [alert])
        self.repository.save(None, [alert])
        metric = self.repository.recent_metrics()[0]
        self.assertEqual(metric.cpu_percent, 37.5)
        self.assertEqual(metric.memory_percent, 40)
        self.assertEqual(metric.disk_percent, 60)
        self.assertEqual(metric.network_received_bps, 1024)
        self.assertEqual(metric.network_sent_bps, 2048)
        self.assertEqual(metric.network_interface, "eth0")
        self.assertEqual(list(self.repository.iter_alerts()), [alert])
        self.assertEqual(self.repository.latest_levels()["cpu"], "warning")

    def test_unknown_rates_are_null_and_real_zero_is_preserved(self) -> None:
        self.repository.save(replace(sample(0), network=NetworkRates("eth0", ready=False)))
        self.repository.save(replace(sample(1), network=NetworkRates(None)))
        self.repository.save(replace(sample(2), network=NetworkRates("eth0")))
        metrics = list(self.repository.iter_metrics())
        self.assertEqual(
            [metric.network_received_bps for metric in metrics], [None, None, 0]
        )
        self.assertEqual(
            [metric.network_sent_bps for metric in metrics], [None, None, 0]
        )
        statistics = {row.name: row for row in self.repository.statistics()}
        self.assertEqual(statistics["network_received_bps"].count, 1)
        self.assertEqual(statistics["network_received_bps"].average, 0)

    def test_period_includes_start_excludes_end_and_accepts_offsets(self) -> None:
        for seconds in (0, 5, 10):
            self.repository.save(sample(seconds), [event(seconds)])
        start = (START + timedelta(seconds=5)).replace(tzinfo=timezone.utc)
        end = (START + timedelta(hours=2, seconds=10)).replace(
            tzinfo=timezone(timedelta(hours=2))
        )
        self.assertEqual(as_utc(end), START + timedelta(seconds=10))
        self.assertEqual(len(list(self.repository.iter_metrics(start, end))), 1)
        self.assertEqual(len(list(self.repository.iter_alerts(start, end))), 1)
        self.assertEqual(self.repository.statistics(start, end)[0].count, 1)
        self.assertEqual(self.repository.alert_counts(start, end)["warning"], 1)

    def test_recent_history_is_bounded_and_has_deterministic_order(self) -> None:
        for seconds in range(5):
            self.repository.save(sample(seconds), [event(seconds)])
        metrics = self.repository.recent_metrics(limit=2)
        alerts = self.repository.recent_alerts(limit=2)
        self.assertEqual(
            [row.recorded_at for row in metrics],
            [START + timedelta(seconds=4), START + timedelta(seconds=3)],
        )
        self.assertEqual([alert.recorded_at for alert in alerts], [
            START + timedelta(seconds=4), START + timedelta(seconds=3),
        ])

    def test_statistics_count_only_measured_values_and_keep_decimals(self) -> None:
        self.repository.save(sample(0, 20.5))
        self.repository.save(replace(sample(1, 40.5), disk_percent=None))
        stats = {row.name: row for row in self.repository.statistics()}
        self.assertEqual(
            (stats["cpu_percent"].minimum, stats["cpu_percent"].average,
             stats["cpu_percent"].maximum, stats["cpu_percent"].count),
            (20.5, 30.5, 40.5, 2),
        )
        self.assertEqual(stats["disk_percent"].count, 1)

    def test_latest_alert_state_and_counts_include_recovery(self) -> None:
        for seconds, level, previous in (
            (0, "warning", "normal"), (1, "critical", "warning"),
            (2, "normal", "critical"),
        ):
            self.repository.save(None, [event(seconds, level, previous)])
        self.assertEqual(
            self.repository.alert_counts(),
            {"normal": 1, "warning": 1, "critical": 1},
        )
        self.assertEqual(self.repository.latest_levels(), {
            "cpu": "normal", "ram": "normal", "disk": "normal",
        })

    def test_invalid_event_rolls_back_metric_and_alert_as_one_transaction(self) -> None:
        with self.assertRaises(IntegrityError):
            self.repository.save(sample(0), [replace(event(0), value=101)])
        self.assertEqual(self.repository.recent_metrics(), [])
        self.assertEqual(self.repository.recent_alerts(), [])

    def test_additional_metric_constraints_reject_invalid_values(self) -> None:
        for changes in (
            {"disk_percent": -1}, {"disk_percent": 101},
            {"network": NetworkRates("eth0", received=-1)},
            {"network": NetworkRates("eth0", sent=-1)},
        ):
            with self.subTest(changes=changes), self.assertRaises(IntegrityError):
                self.repository.save(replace(sample(0), **changes))

    def test_empty_statistics_and_alerts(self) -> None:
        for stats in self.repository.statistics():
            self.assertEqual(
                (stats.count, stats.minimum, stats.average, stats.maximum),
                (0, None, None, None),
            )
        self.assertEqual(self.repository.alert_counts(), {
            "normal": 0, "warning": 0, "critical": 0,
        })

    def test_csv_contains_summary_samples_and_events_from_selected_period(self) -> None:
        for seconds, cpu in ((0, 20), (5, 40), (10, 60)):
            self.repository.save(sample(seconds, cpu), [event(seconds)])
        path = self.directory / "report.csv"
        self.reports.generate(
            path, "csv", start=START, end=START + timedelta(seconds=10)
        )
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        samples = [row for row in rows if row["tipo"] == "amostra"]
        alerts = [row for row in rows if row["tipo"] == "alerta"]
        self.assertEqual(len(samples), 2)
        self.assertEqual(len(alerts), 2)
        self.assertEqual(samples[0]["cpu_percent"], "20.0")
        self.assertEqual(samples[0]["recebido_bps"], "1024.0")
        cpu = next(row for row in rows if row["tipo"] == "resumo" and row["componente"] == "CPU")
        self.assertEqual((cpu["amostras"], cpu["media"], cpu["maximo"]), ("2", "30.0", "40.0"))
        self.assertEqual(rows[0]["fim_utc"], "2026-12-08T12:00:10Z")
        warning_count = next(
            row for row in rows if row["tipo"] == "contagem_alertas" and row["nivel"] == "AVISO"
        )
        self.assertEqual(warning_count["ocorrencias"], "2")

    def test_csv_does_not_interpret_interface_names_as_formulas(self) -> None:
        self.repository.save(replace(sample(0), network=NetworkRates("=2+2")))
        path = self.directory / "safe.csv"
        self.reports.generate(path, "csv", end=START + timedelta(seconds=1))
        with path.open(encoding="utf-8-sig", newline="") as stream:
            row = next(row for row in csv.DictReader(stream) if row["tipo"] == "amostra")
        self.assertEqual(row["interface"], "'=2+2")

    def test_html_has_dracula_palette_escaped_content_and_summary(self) -> None:
        self.repository.save(
            replace(sample(0), network=NetworkRates("<script>x</script>[red]"))
        )
        self.repository.save(None, [event(0, "critical")])
        path = self.directory / "report.html"
        self.reports.generate(path, "html", end=START + timedelta(seconds=1))
        html = path.read_text()
        self.assertIn('<html lang="pt-BR">', html)
        self.assertIn(COLORS["background"].lower(), html.lower())
        self.assertIn(COLORS["purple"].lower(), html.lower())
        self.assertIn("Resumo", html)
        self.assertIn("Críticos: 1", html)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("[red]", html)

    def test_reports_handle_an_empty_period(self) -> None:
        html_path = self.directory / "empty.html"
        self.reports.generate(html_path, "html", end=START)
        self.assertIn("Nenhuma amostra no período", html_path.read_text())
        csv_path = self.directory / "empty.csv"
        self.reports.generate(csv_path, "csv", end=START)
        with csv_path.open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        self.assertFalse(any(row["tipo"] == "amostra" for row in rows))

    def test_existing_report_is_never_overwritten(self) -> None:
        for format in ("csv", "html"):
            path = self.directory / f"existing.{format}"
            path.write_text("user content")
            with self.subTest(format=format), self.assertRaises(FileExistsError):
                self.reports.generate(path, format, end=START)
            self.assertEqual(path.read_text(), "user content")

    def test_partial_csv_is_removed_when_query_fails(self) -> None:
        def fail(*args):
            raise SQLAlchemyError("query failed")
            yield

        path = self.directory / "partial.csv"
        with (
            patch.object(self.repository, "iter_metrics", side_effect=fail),
            self.assertRaises(SQLAlchemyError),
        ):
            self.reports.generate(path, "csv", end=START)
        self.assertFalse(path.exists())

    def test_rejects_invalid_period_or_format_without_creating_file(self) -> None:
        path = self.directory / "invalid.csv"
        for options in (
            {"start": START, "end": START},
            {"start": START + timedelta(days=1), "end": START},
            {"format": "pdf"},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.reports.generate(path, **options)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
