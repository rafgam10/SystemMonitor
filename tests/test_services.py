from datetime import datetime, timedelta
import unittest
from unittest.mock import Mock, patch

from sqlalchemy.exc import SQLAlchemyError

from src.monitors.network import NetworkRates
from src.services.alerts import AlertManager, AlertRule
from src.services.collector import Collector, MetricSnapshot
from src.services.monitor import MonitorSession
from src.storage.history import HistoryRepository


def snapshot(
    seconds: float, cpu: float = 20, ram: float = 30, disk: float | None = 40
) -> MetricSnapshot:
    return MetricSnapshot(
        datetime(2026, 12, 8) + timedelta(seconds=seconds),
        seconds, cpu, ram, disk, NetworkRates("eth0", received=1024, sent=2048),
    )


class CollectorTests(unittest.TestCase):
    def test_collects_each_resource_once_and_shares_timestamp(self) -> None:
        cpu, ram, disk, network = Mock(), Mock(), Mock(), Mock()
        cpu._get_cpu_use.return_value = 25.5
        ram._get_ram_use.return_value = 50.5
        disk._get_disk_use.return_value = 75.5
        network._get_network_use.return_value = NetworkRates("eth0", 1024, 2048)
        with (
            patch("src.services.collector.monotonic", return_value=12.5),
            patch("src.services.collector.utc_now", return_value=datetime(2026, 12, 8)),
        ):
            result = Collector(cpu, ram, disk, network).collect()
        self.assertEqual(result.cpu_percent, 25.5)
        self.assertEqual(result.memory_percent, 50.5)
        self.assertEqual(result.disk_percent, 75.5)
        self.assertEqual(result.sampled_at, 12.5)
        for resource, method in (
            (cpu, "_get_cpu_use"), (ram, "_get_ram_use"),
            (disk, "_get_disk_use"), (network, "_get_network_use"),
        ):
            getattr(resource, method).assert_called_once_with()

    def test_unavailable_disk_is_not_faked_as_zero(self) -> None:
        cpu, ram, disk, network = Mock(), Mock(), Mock(), Mock()
        cpu._get_cpu_use.return_value = 25
        ram._get_ram_use.return_value = 50
        disk._get_disk_use.side_effect = OSError("unmounted")
        network._get_network_use.return_value = NetworkRates(None)
        self.assertIsNone(Collector(cpu, ram, disk, network).collect().disk_percent)


class AlertTests(unittest.TestCase):
    def test_high_usage_requires_five_seconds_and_does_not_repeat(self) -> None:
        manager = AlertManager()
        self.assertEqual(manager.evaluate(snapshot(0, cpu=90)), [])
        self.assertEqual(manager.evaluate(snapshot(4.99, cpu=99)), [])
        events = manager.evaluate(snapshot(5, cpu=95))
        self.assertEqual(len(events), 1)
        self.assertEqual((events[0].component, events[0].level), ("cpu", "critical"))
        self.assertEqual(events[0].previous_level, "normal")
        self.assertEqual(events[0].recorded_at, snapshot(5).recorded_at)
        self.assertEqual(manager.evaluate(snapshot(100, cpu=95)), [])

    def test_short_spike_is_not_an_alert(self) -> None:
        manager = AlertManager()
        manager.evaluate(snapshot(0, cpu=100))
        self.assertEqual(manager.evaluate(snapshot(4, cpu=20)), [])
        self.assertEqual(manager.evaluate(snapshot(10, cpu=20)), [])

    def test_warning_timer_survives_oscillation_around_critical_threshold(self) -> None:
        manager = AlertManager()
        for seconds, value in ((0, 89), (2, 91), (4, 89)):
            self.assertEqual(manager.evaluate(snapshot(seconds, cpu=value)), [])
        self.assertEqual(manager.evaluate(snapshot(5, cpu=91))[0].level, "warning")
        self.assertEqual(manager.evaluate(snapshot(10, cpu=91))[0].level, "critical")

    def test_hysteresis_and_recovery(self) -> None:
        rules = {name: AlertRule(confirmation_seconds=0) for name in ("cpu", "ram", "disk")}
        manager = AlertManager(rules)
        self.assertEqual(manager.evaluate(snapshot(0, cpu=90))[0].level, "critical")
        self.assertEqual(manager.evaluate(snapshot(1, cpu=85)), [])
        self.assertEqual(manager.evaluate(snapshot(2, cpu=84))[0].level, "warning")
        self.assertEqual(manager.evaluate(snapshot(3, cpu=75)), [])
        recovery = manager.evaluate(snapshot(4, cpu=74))[0]
        self.assertEqual((recovery.level, recovery.previous_level), ("normal", "warning"))
        self.assertEqual(recovery.threshold, 75)

    def test_recovery_also_requires_stable_readings(self) -> None:
        manager = AlertManager()
        manager.evaluate(snapshot(0, cpu=95))
        manager.evaluate(snapshot(5, cpu=95))
        manager.evaluate(snapshot(6, cpu=20))
        self.assertEqual(manager.evaluate(snapshot(10.9, cpu=20)), [])
        self.assertEqual(manager.evaluate(snapshot(11, cpu=20))[0].level, "normal")

    def test_unavailable_metric_does_not_clear_an_active_alert(self) -> None:
        manager = AlertManager()
        manager.evaluate(snapshot(0, disk=95))
        manager.evaluate(snapshot(5, disk=95))
        self.assertEqual(manager.evaluate(snapshot(6, disk=None)), [])
        self.assertEqual(manager.levels["disk"], "critical")
        self.assertEqual(manager.evaluate(snapshot(10, disk=20)), [])
        self.assertEqual(manager.evaluate(snapshot(15, disk=20))[0].level, "normal")

    def test_rules_are_independent_and_configurable(self) -> None:
        manager = AlertManager(
            {
                "cpu": AlertRule(warning=85, critical=95, confirmation_seconds=0),
                "ram": AlertRule(confirmation_seconds=0),
                "disk": AlertRule(confirmation_seconds=0),
            }
        )
        events = manager.evaluate(snapshot(0, cpu=90, ram=90, disk=80))
        self.assertEqual(
            {event.component: event.level for event in events},
            {"cpu": "warning", "ram": "critical", "disk": "warning"},
        )

    def test_restored_alert_is_not_duplicated_and_can_recover(self) -> None:
        manager = AlertManager(initial_levels={"cpu": "critical"})
        self.assertEqual(manager.evaluate(snapshot(0, cpu=95)), [])
        manager.evaluate(snapshot(1, cpu=20))
        event = manager.evaluate(snapshot(6, cpu=20))[0]
        self.assertEqual((event.previous_level, event.level), ("critical", "normal"))

    def test_invalid_rules_are_rejected(self) -> None:
        for options in (
            {"warning": 90, "critical": 80}, {"critical": 101},
            {"warning": float("nan")}, {"confirmation_seconds": -1},
            {"confirmation_seconds": float("inf")}, {"recovery_margin": 80},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                AlertRule(**options)


class MonitorSessionTests(unittest.TestCase):
    def repository(self) -> Mock:
        repository = Mock(spec=HistoryRepository)
        repository.recent_metrics.return_value = []
        repository.recent_alerts.return_value = []
        repository.latest_levels.return_value = {}
        return repository

    def test_history_cadence_is_independent_of_ui_ticks(self) -> None:
        repository = self.repository()
        collector = Mock(spec=Collector)
        samples = [snapshot(time) for time in (0, 1, 4.99, 5, 9.9, 10)]
        collector.collect.side_effect = samples
        session = MonitorSession(collector, repository)
        for sample in samples:
            self.assertIs(session.tick(), sample)
        self.assertEqual(collector.collect.call_count, 6)
        self.assertEqual(
            [call.args[0].sampled_at for call in repository.save.call_args_list],
            [0, 5, 10],
        )

    def test_pending_alert_is_flushed_on_exit(self) -> None:
        repository = self.repository()
        collector = Mock(spec=Collector)
        collector.collect.side_effect = [snapshot(0), snapshot(1, cpu=95)]
        rules = {name: AlertRule(confirmation_seconds=0) for name in ("cpu", "ram", "disk")}
        session = MonitorSession(collector, repository, rules)
        session.tick()
        session.tick()
        self.assertEqual(len(session.pending), 1)
        session.close()
        self.assertIsNone(repository.save.call_args.args[0])
        self.assertEqual(session.pending, [])

    def test_failed_write_retries_without_losing_or_duplicating_events(self) -> None:
        repository = self.repository()
        saved = []

        def save(sample, events):
            saved.append((sample, list(events)))
            if len(saved) == 1:
                raise SQLAlchemyError("busy")

        repository.save.side_effect = save
        collector = Mock(spec=Collector)
        collector.collect.side_effect = [
            snapshot(0, cpu=95), snapshot(1, cpu=95), snapshot(5, cpu=95)
        ]
        rules = {name: AlertRule(confirmation_seconds=0) for name in ("cpu", "ram", "disk")}
        session = MonitorSession(collector, repository, rules)
        session.tick()
        self.assertIsNotNone(session.storage_error)
        event_id = session.pending[0].id
        session.tick()
        self.assertEqual(len(saved), 1)
        session.tick()
        self.assertIsNone(session.storage_error)
        self.assertEqual(session.pending, [])
        self.assertEqual([events[0].id for _, events in saved], [event_id, event_id])

    def test_old_or_unavailable_database_does_not_stop_collection(self) -> None:
        repository = self.repository()
        repository.recent_metrics.side_effect = [SQLAlchemyError("old schema"), []]
        collector = Mock(spec=Collector)
        collector.collect.return_value = snapshot(0)
        session = MonitorSession(collector, repository)
        self.assertIsNotNone(session.storage_error)
        self.assertIs(session.tick(), collector.collect.return_value)
        self.assertIsNone(session.storage_error)


if __name__ == "__main__":
    unittest.main()
