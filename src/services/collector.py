from dataclasses import dataclass
from time import monotonic
from datetime import datetime

from src.monitors.cpu import CPU
from src.monitors.disk import DISK
from src.monitors.memory import RAM
from src.monitors.network import NETWORK, NetworkRates
from src.utils.dates import utc_now


@dataclass(frozen=True)
class MetricSnapshot:
    recorded_at: datetime
    sampled_at: float
    cpu_percent: float
    memory_percent: float
    disk_percent: float | None
    network: NetworkRates


class Collector:
    """Uma única amostra alimenta a tela, os alertas e a persistência."""

    def __init__(
        self,
        cpu: CPU | None = None,
        ram: RAM | None = None,
        disk: DISK | None = None,
        network: NETWORK | None = None,
    ):
        self.cpu = cpu if cpu is not None else CPU()
        self.ram = ram if ram is not None else RAM()
        self.disk = disk if disk is not None else DISK()
        self.network = network if network is not None else NETWORK()

    def collect(self) -> MetricSnapshot:
        cpu = self.cpu._get_cpu_use()
        memory = self.ram._get_ram_use()
        try:
            disk = self.disk._get_disk_use()
        except OSError:
            disk = None
        network = self.network._get_network_use()
        return MetricSnapshot(
            recorded_at=utc_now(),
            sampled_at=monotonic(),
            cpu_percent=cpu,
            memory_percent=memory,
            disk_percent=disk,
            network=network,
        )
