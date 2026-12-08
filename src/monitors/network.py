from dataclasses import dataclass
from pathlib import Path
from time import monotonic

import psutil


@dataclass(frozen=True)
class NetworkRates:
    """Taxas de recebimento e envio em bytes por segundo."""

    interface: str | None
    received: float = 0.0
    sent: float = 0.0
    ready: bool = True


class NETWORK:
    def __init__(self, interface: str | None = None):
        self.interface = interface
        self._previous: tuple[str, float, int, int] | None = None

    def _get_network_use(self) -> NetworkRates:
        try:
            counters = psutil.net_io_counters(pernic=True, nowrap=False)
            stats = psutil.net_if_stats()
        except (OSError, psutil.Error):
            self._previous = None
            return NetworkRates(None)

        active = [
            name
            for name, info in stats.items()
            if info.isup
            and name in counters
            and "loopback" not in info.flags.split(",")
        ]

        if self.interface is not None:
            interface = self.interface if self.interface in active else None
        else:
            interface = self._get_default_interface(active)
            if interface is None:
                interface = max(
                    active,
                    key=lambda name: counters[name].bytes_recv + counters[name].bytes_sent,
                    default=None,
                )

        if interface is None:
            self._previous = None
            return NetworkRates(None)

        current = counters[interface]
        now = monotonic()
        previous = self._previous

        # A primeira leitura, ou uma troca de interface, estabelece a referência.
        if previous is None or previous[0] != interface:
            self._previous = (interface, now, current.bytes_recv, current.bytes_sent)
            return NetworkRates(interface, ready=False)

        elapsed = now - previous[1]
        if elapsed <= 0:
            return NetworkRates(interface, ready=False)

        self._previous = (interface, now, current.bytes_recv, current.bytes_sent)
        if current.bytes_recv < previous[2] or current.bytes_sent < previous[3]:
            return NetworkRates(interface, ready=False)
        return NetworkRates(
            interface,
            received=max(0, current.bytes_recv - previous[2]) / elapsed,
            sent=max(0, current.bytes_sent - previous[3]) / elapsed,
        )

    @staticmethod
    def _get_default_interface(active: list[str]) -> str | None:
        """Prefere a rota IPv4 padrão do Linux, com a menor métrica."""
        try:
            lines = Path("/proc/net/route").read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return None

        routes: list[tuple[int, str]] = []
        for line in lines[1:]:
            fields = line.split()
            if (
                len(fields) < 8
                or fields[0] not in active
                or fields[1] != "00000000"
                or fields[7] != "00000000"
            ):
                continue

            try:
                flags = int(fields[3], 16)
                metric = int(fields[6])
            except ValueError:
                continue

            if flags & 0x1 and not flags & 0x200:
                routes.append((metric, fields[0]))

        return min(routes)[1] if routes else None
