from dataclasses import replace
from datetime import datetime
from io import StringIO
import unittest

from rich.color import Color
from rich.segment import Segment

from src.components.dashboard import Dashboard
from src.components.painel import Painel
from src.monitors.network import NetworkRates
from src.services.alerts import AlertEvent
from src.services.collector import MetricSnapshot
from src.storage.models import SystemMetric
from src.utils.colors import COLORS
from src.utils.theme import create_console


class PainelTests(unittest.TestCase):
    def test_header_is_centered_in_regular_and_compact_panels(self) -> None:
        title = "SystemMonitor v0.1.0"
        for width in (40, 41, 80, 81, 120, 121):
            for compact in (False, True):
                with self.subTest(width=width, compact=compact):
                    output = StringIO()
                    console = create_console(
                        file=output, width=width, color_system=None
                    )
                    console.print(Painel(compact=compact))
                    lines = output.getvalue().splitlines()
                    self.assertEqual(len(lines), 3 if compact else 5)
                    line = next(line for line in lines if title in line)
                    left = line.index(title)
                    right = len(line) - left - len(title)
                    self.assertEqual(len(line), width)
                    self.assertLessEqual(abs(left - right), 1)

    def test_centered_header_keeps_title_color_and_background(self) -> None:
        console = create_console(
            file=StringIO(), width=80, force_terminal=True, color_system="truecolor"
        )
        title = next(
            segment
            for segment in console.render(Painel())
            if "SystemMonitor v0.1.0" in segment.text
        )
        self.assertIsNotNone(title.style)
        self.assertEqual(
            title.style.color if title.style else None,
            Color.parse(COLORS["purple"]),
        )
        self.assertEqual(
            title.style.bgcolor if title.style else None,
            Color.parse(COLORS["surface"]),
        )
        self.assertTrue(title.style.bold if title.style else False)


class DashboardTests(unittest.TestCase):
    def dashboard(self, levels=None, error=None, disk=25) -> Dashboard:
        snapshot = MetricSnapshot(
            datetime(2026, 12, 8, 12), 0, 35, 60, disk,
            NetworkRates("wlo1", received=2 * 1024**2, sent=180 * 1024),
        )
        metric = SystemMetric(
            recorded_at=snapshot.recorded_at, cpu_percent=35, memory_percent=60,
            disk_percent=disk, network_interface="wlo1",
            network_received_bps=snapshot.network.received,
            network_sent_bps=snapshot.network.sent,
        )
        dashboard = Dashboard()
        dashboard.atualizar(
            snapshot, levels or {"cpu": "normal", "ram": "normal", "disk": "normal"},
            [metric], [], error,
        )
        return dashboard

    def render(self, dashboard, width, height):
        console = create_console(
            file=StringIO(), width=width, height=height,
            force_terminal=True, color_system="truecolor",
        )
        lines = console.render_lines(
            dashboard, console.options.update_dimensions(width, height)
        )
        text = "\n".join("".join(segment.text for segment in line) for line in lines)
        return lines, text

    def test_layout_fits_large_normal_and_small_terminals(self) -> None:
        for width, height in ((140, 40), (110, 28), (100, 25), (80, 24), (60, 20), (40, 12)):
            with self.subTest(width=width, height=height):
                lines, text = self.render(self.dashboard(), width, height)
                self.assertEqual(len(lines), height)
                self.assertTrue(all(Segment.get_line_length(line) == width for line in lines))
                for label in ("SystemMonitor", "Status", "CPU", "RAM", "DISK", "NETWORK"):
                    self.assertIn(label, text)
                self.assertIn("Histórico", text)
                self.assertIn("Ctrl+C", "".join(segment.text for segment in lines[-1]))
                if height >= 20:
                    self.assertIn("Alertas", text)

    def test_background_is_dracula_and_header_uses_surface(self) -> None:
        lines, _ = self.render(self.dashboard(), 100, 25)
        backgrounds = {
            segment.style.bgcolor for line in lines for segment in line if segment.style
        }
        self.assertIn(Color.parse(COLORS["background"]), backgrounds)
        self.assertIn(Color.parse(COLORS["surface"]), backgrounds)
        for line in lines:
            for segment in line:
                if segment.text and not segment.control:
                    self.assertIsNotNone(segment.style.bgcolor if segment.style else None)

    def test_warning_critical_and_recovery_change_colors_without_rebuilding_bars(self) -> None:
        dashboard = self.dashboard()
        cpu = dashboard.cpu
        snapshot = replace(dashboard.snapshot, cpu_percent=95, memory_percent=85)
        dashboard.atualizar(
            snapshot,
            {"cpu": "critical", "ram": "warning", "disk": "normal"},
            dashboard.history, [], None,
        )
        self.assertIs(dashboard.cpu, cpu)
        self.assertEqual(dashboard.cpu.bar_column.complete_style, COLORS["red"])
        self.assertEqual(dashboard.ram.bar_column.complete_style, COLORS["yellow"])
        _, text = self.render(dashboard, 140, 35)
        self.assertIn("CPU: CRÍTICO", text)
        self.assertIn("RAM: AVISO", text)
        dashboard.atualizar(
            replace(snapshot, cpu_percent=30, memory_percent=40),
            {"cpu": "normal", "ram": "normal", "disk": "normal"},
            dashboard.history, [], None,
        )
        self.assertEqual(dashboard.cpu.bar_column.complete_style, COLORS["purple"])
        self.assertEqual(dashboard.ram.bar_column.complete_style, COLORS["green"])

    def test_unavailable_disk_is_not_shown_as_zero(self) -> None:
        _, text = self.render(self.dashboard(disk=None), 100, 25)
        self.assertIn("DISK  indisponível", text)

    def test_database_problem_is_visible_without_hiding_live_metrics(self) -> None:
        dashboard = self.dashboard(error="Aplique as migrações.")
        _, text = self.render(dashboard, 100, 25)
        self.assertIn("Aplique as migrações.", text)
        self.assertIn("Histórico indisponível", text)
        self.assertIn("NETWORK", text)

    def test_recent_alert_transitions_are_visible(self) -> None:
        dashboard = self.dashboard(levels={"cpu": "critical", "ram": "normal", "disk": "normal"})
        dashboard.events = (
            AlertEvent("cpu", "critical", "warning", 95, 90, datetime(2026, 12, 8, 12)),
        )
        _, text = self.render(dashboard, 100, 25)
        self.assertIn("12:00:00 CPU: CRÍTICO", text)

    def test_very_small_terminal_has_a_readable_fallback(self) -> None:
        for width, height in ((30, 10), (100, 8)):
            with self.subTest(width=width, height=height):
                _, text = self.render(self.dashboard(), width, height)
                self.assertIn("SystemMonitor", text)
                self.assertIn("terminal", text)


if __name__ == "__main__":
    unittest.main()
