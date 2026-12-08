from io import StringIO
from datetime import datetime
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rich.color import Color
from rich.console import Console

from src.components.network import Network_Custom
from src.monitors.network import NETWORK, NetworkRates
from src.services.collector import Collector, MetricSnapshot
from src.storage.history import HistoryRepository
from src.utils.colors import COLORS


def counters(received: int, sent: int) -> SimpleNamespace:
    return SimpleNamespace(bytes_recv=received, bytes_sent=sent)


def interface(isup: bool = True, loopback: bool = False) -> SimpleNamespace:
    flags = "up,loopback,running" if loopback else "up,broadcast,running"
    return SimpleNamespace(isup=isup, flags=flags)


ROUTES = (
    "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
    "eth0 00000000 0100000A 0003 0 0 100 00000000 0 0 0\n"
)


class NetworkMonitorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.counters = patch("src.monitors.network.psutil.net_io_counters").start()
        self.stats = patch("src.monitors.network.psutil.net_if_stats").start()
        self.clock = patch("src.monitors.network.monotonic", return_value=10.0).start()
        self.routes = patch(
            "src.monitors.network.Path.read_text", return_value=ROUTES
        ).start()
        self.addCleanup(patch.stopall)
        self.counters.return_value = {"eth0": counters(1000, 2000)}
        self.stats.return_value = {"eth0": interface()}

    def test_first_sample_establishes_baseline(self) -> None:
        monitor = NETWORK()
        self.assertEqual(monitor._get_network_use(), NetworkRates("eth0", ready=False))
        self.counters.assert_called_once_with(pernic=True, nowrap=False)

    def test_rates_use_counter_differences_and_actual_elapsed_time(self) -> None:
        monitor = NETWORK()
        monitor._get_network_use()
        self.counters.return_value = {"eth0": counters(5000, 10000)}
        self.clock.return_value = 12.0

        self.assertEqual(
            monitor._get_network_use(),
            NetworkRates("eth0", received=2000.0, sent=4000.0),
        )

    def test_default_route_prevents_summing_virtual_interfaces(self) -> None:
        self.stats.return_value.update(
            {"lo": interface(loopback=True), "veth0": interface()}
        )
        self.counters.return_value.update(
            {"lo": counters(1000000, 1000000), "veth0": counters(2000000, 2000000)}
        )

        self.assertEqual(NETWORK()._get_network_use(), NetworkRates("eth0", ready=False))

    def test_lowest_metric_active_default_route_is_selected(self) -> None:
        self.stats.return_value.update({"wlan0": interface(), "down0": interface(False)})
        self.counters.return_value.update(
            {"wlan0": counters(0, 0), "down0": counters(0, 0)}
        )
        self.routes.return_value += (
            "wlan0 00000000 0100000A 0003 0 0 50 00000000 0 0 0\n"
            "down0 00000000 0100000A 0003 0 0 1 00000000 0 0 0\n"
        )

        self.assertEqual(NETWORK()._get_network_use(), NetworkRates("wlan0", ready=False))

    def test_unavailable_route_table_falls_back_to_one_active_interface(self) -> None:
        self.routes.side_effect = OSError("route table unavailable")
        self.stats.return_value.update({"lo": interface(loopback=True)})
        self.counters.return_value.update({"lo": counters(1000000, 1000000)})

        self.assertEqual(NETWORK()._get_network_use(), NetworkRates("eth0", ready=False))

    def test_malformed_and_rejected_routes_are_ignored(self) -> None:
        self.routes.return_value = (
            "Iface Destination Gateway Flags RefCnt Use Metric Mask\n"
            "invalid\n"
            "eth0 00000000 0 invalid 0 0 1 00000000\n"
            "eth0 00000000 0 0003 0 0 invalid 00000000\n"
            "eth0 00000000 0 0201 0 0 1 00000000\n"
        )

        self.assertIsNone(NETWORK._get_default_interface(["eth0"]))

    def test_explicit_interface_is_honored(self) -> None:
        self.stats.return_value["wlan0"] = interface()
        self.counters.return_value["wlan0"] = counters(100, 200)

        self.assertEqual(
            NETWORK(interface="wlan0")._get_network_use(), NetworkRates("wlan0", ready=False)
        )
        self.routes.assert_not_called()

    def test_unavailable_explicit_interface_does_not_silently_switch(self) -> None:
        self.assertEqual(
            NETWORK(interface="missing0")._get_network_use(), NetworkRates(None)
        )

    def test_loopback_only_is_reported_as_unavailable(self) -> None:
        self.stats.return_value = {"lo": interface(loopback=True)}
        self.counters.return_value = {"lo": counters(1000, 2000)}

        self.assertEqual(NETWORK()._get_network_use(), NetworkRates(None))

    def test_counter_reset_does_not_produce_negative_rates(self) -> None:
        monitor = NETWORK()
        monitor._get_network_use()
        self.counters.return_value = {"eth0": counters(100, 50)}
        self.clock.return_value = 11.0
        self.assertEqual(monitor._get_network_use(), NetworkRates("eth0", ready=False))

        self.counters.return_value = {"eth0": counters(400, 350)}
        self.clock.return_value = 12.0
        self.assertEqual(
            monitor._get_network_use(), NetworkRates("eth0", received=300, sent=300)
        )

    def test_zero_elapsed_time_preserves_previous_baseline(self) -> None:
        monitor = NETWORK()
        monitor._get_network_use()
        self.counters.return_value = {"eth0": counters(3000, 6000)}
        self.assertEqual(monitor._get_network_use(), NetworkRates("eth0", ready=False))

        self.counters.return_value = {"eth0": counters(5000, 10000)}
        self.clock.return_value = 12.0
        self.assertEqual(
            monitor._get_network_use(),
            NetworkRates("eth0", received=2000, sent=4000),
        )

    def test_interface_change_starts_a_new_baseline(self) -> None:
        monitor = NETWORK()
        monitor._get_network_use()
        self.stats.return_value = {"wlan0": interface()}
        self.counters.return_value = {"wlan0": counters(1000000, 2000000)}
        self.clock.return_value = 11.0
        self.assertEqual(monitor._get_network_use(), NetworkRates("wlan0", ready=False))

        self.counters.return_value = {"wlan0": counters(1001024, 2002048)}
        self.clock.return_value = 12.0
        self.assertEqual(
            monitor._get_network_use(),
            NetworkRates("wlan0", received=1024, sent=2048),
        )

    def test_disconnect_and_reconnect_reset_baseline(self) -> None:
        monitor = NETWORK()
        monitor._get_network_use()
        self.stats.return_value = {}
        self.assertEqual(monitor._get_network_use(), NetworkRates(None))

        self.stats.return_value = {"eth0": interface()}
        self.counters.return_value = {"eth0": counters(1000000, 2000000)}
        self.clock.return_value = 20.0
        self.assertEqual(monitor._get_network_use(), NetworkRates("eth0", ready=False))

    def test_collection_error_is_reported_as_unavailable(self) -> None:
        monitor = NETWORK()
        monitor._get_network_use()
        self.counters.side_effect = OSError("interface unavailable")
        self.assertEqual(monitor._get_network_use(), NetworkRates(None))

        self.counters.side_effect = None
        self.counters.return_value = {"eth0": counters(1000000, 2000000)}
        self.clock.return_value = 20.0
        self.assertEqual(monitor._get_network_use(), NetworkRates("eth0", ready=False))


class NetworkComponentTests(unittest.TestCase):
    def test_formats_byte_rates_with_binary_units(self) -> None:
        for value, expected in (
            (0, "0.0 B/s"),
            (512, "512.0 B/s"),
            (1024, "1.0 KiB/s"),
            (1536, "1.5 KiB/s"),
            (2 * 1024**2, "2.0 MiB/s"),
            (1024**3, "1.0 GiB/s"),
        ):
            with self.subTest(value=value):
                self.assertEqual(Network_Custom._format_rate(value), expected)

    def test_displays_received_and_sent_rates_without_percentage(self) -> None:
        component = Network_Custom(
            NetworkRates("eth0", received=2 * 1024**2, sent=180 * 1024)
        )
        self.assertEqual(
            component.__rich__().plain,
            "NETWORK (eth0)  ↓ 2.0 MiB/s  ↑ 180.0 KiB/s",
        )
        self.assertNotIn("%", component.__rich__().plain)

    def test_updates_display_without_recreating_component(self) -> None:
        component = Network_Custom(NetworkRates("eth0"))
        component.atualizar(NetworkRates("eth0", received=1024, sent=2048))
        self.assertIn("↓ 1.0 KiB/s  ↑ 2.0 KiB/s", component.__rich__().plain)

    def test_preserves_arrow_colors_after_each_update(self) -> None:
        component = Network_Custom(NetworkRates("eth0"))
        for value in (
            NetworkRates("eth0"),
            NetworkRates("wlan0", received=2 * 1024**2, sent=180 * 1024),
        ):
            with self.subTest(value=value):
                component.atualizar(value)
                text = component.__rich__()
                self.assertEqual(text.style, COLORS["cyan"])
                self.assertEqual(
                    [
                        (text.plain[span.start:span.end], span.style)
                        for span in text.spans
                    ],
                    [("↓", COLORS["green"]), ("↑", COLORS["red"])],
                )

    def test_label_and_rates_are_cyan_with_distinct_arrow_colors(self) -> None:
        component = Network_Custom(
            NetworkRates("eth0", received=2 * 1024**2, sent=180 * 1024)
        )
        console = Console(
            file=StringIO(), force_terminal=True, color_system="truecolor", width=100
        )
        for segment in console.render(component):
            if not segment.text.strip():
                continue
            color = {"↓": "green", "↑": "red"}.get(segment.text, "cyan")
            self.assertEqual(
                segment.style.color if segment.style else None,
                Color.parse(COLORS[color]),
            )

    def test_displays_unavailable_interface(self) -> None:
        component = Network_Custom(NetworkRates(None))
        self.assertEqual(component.__rich__().plain, "NETWORK  sem interface ativa")
        self.assertEqual(component.__rich__().spans, [])

    def test_first_reading_is_not_displayed_as_zero_traffic(self) -> None:
        component = Network_Custom(NetworkRates("eth0", ready=False))
        self.assertIn("↓ —  ↑ —", component.__rich__().plain)
        self.assertNotIn("B/s", component.__rich__().plain)


class NetworkCliTests(unittest.TestCase):
    def test_network_row_is_updated_inside_existing_panel(self) -> None:
        import src.cli as cli_module

        collector = Mock(spec=Collector)
        collector.collect.return_value = MetricSnapshot(
            datetime(2026, 12, 8), 0, 25, 50, 75,
            NetworkRates("eth0", received=1024**2, sent=2048),
        )
        repository = Mock(spec=HistoryRepository)
        repository.recent_metrics.return_value = []
        repository.recent_alerts.return_value = []
        repository.latest_levels.return_value = {}
        with (
            patch.object(cli_module, "Live") as live,
            patch.object(cli_module, "sleep", side_effect=KeyboardInterrupt),
        ):
            self.assertEqual(cli_module.run_monitor(collector, repository), 0)
        collector.collect.assert_called_once()
        repository.save.assert_called_once()

        output = StringIO()
        Console(file=output, width=100, height=25, color_system=None).print(
            live.call_args.args[0]
        )
        text = output.getvalue()
        for label in ("CPU", "RAM", "DISK", "Status"):
            self.assertIn(label, text)
        network_line = next(line for line in text.splitlines() if "NETWORK" in line)
        self.assertIn("NETWORK (eth0)", network_line)
        self.assertIn("↓ 1.0 MiB/s", network_line)
        self.assertIn("↑ 2.0 KiB/s", network_line)
        self.assertNotIn("%", network_line)

        console = Console(
            file=StringIO(),
            width=100,
            height=25,
            force_terminal=True,
            color_system="truecolor",
        )
        segments = list(console.render(live.call_args.args[0]))
        for label, color in (("CPU", "purple"), ("RAM", "green"), ("DISK", "orange")):
            matches = [segment for segment in segments if segment.text.strip() == label]
            self.assertTrue(matches, label)
            for segment in matches:
                self.assertEqual(
                    segment.style.color if segment.style else None,
                    Color.parse(COLORS[color]),
                )


if __name__ == "__main__":
    unittest.main()
