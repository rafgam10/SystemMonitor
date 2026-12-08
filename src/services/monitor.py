from collections import deque
from math import isfinite
from typing import Mapping

from sqlalchemy.exc import SQLAlchemyError

from src.services.alerts import AlertEvent, AlertManager, AlertRule
from src.services.collector import Collector, MetricSnapshot
from src.storage.history import HistoryRepository
from src.storage.models import SystemMetric


HISTORY_ERROR = (
    "Histórico indisponível. Execute python -m alembic upgrade head "
    "e confira o acesso ao banco."
)


class MonitorSession:
    """Coordena coleta e alertas sem vincular a gravação à taxa de renderização."""

    def __init__(
        self,
        collector: Collector,
        repository: HistoryRepository,
        rules: Mapping[str, AlertRule] | None = None,
        history_interval: float = 5.0,
    ):
        if not isfinite(history_interval) or history_interval <= 0:
            raise ValueError("O intervalo do histórico deve ser positivo e finito.")
        self.collector = collector
        self.repository = repository
        self.history_interval = history_interval
        self.history: list[SystemMetric] = []
        self.events: deque[AlertEvent] = deque(maxlen=20)
        self.pending: list[AlertEvent] = []
        self.storage_error: str | None = None
        self._next_write: float | None = None
        levels = None
        try:
            self.history = repository.recent_metrics()
            self.events.extend(repository.recent_alerts(limit=20))
            levels = repository.latest_levels()
        except (SQLAlchemyError, OSError):
            self.storage_error = HISTORY_ERROR
        self.alerts = AlertManager(rules, initial_levels=levels)

    def tick(self) -> MetricSnapshot:
        snapshot = self.collector.collect()
        for event in self.alerts.evaluate(snapshot):
            self.pending.append(event)
            self.events.appendleft(event)

        if self._next_write is None or snapshot.sampled_at >= self._next_write:
            self._write(snapshot)
            self._next_write = snapshot.sampled_at + self.history_interval
        return snapshot

    def _write(self, snapshot: MetricSnapshot | None) -> None:
        try:
            self.repository.save(snapshot, self.pending)
        except (SQLAlchemyError, OSError):
            self.storage_error = HISTORY_ERROR
            return

        self.pending.clear()
        self.storage_error = None
        try:
            self.history = self.repository.recent_metrics()
        except (SQLAlchemyError, OSError):
            self.storage_error = HISTORY_ERROR

    def close(self) -> None:
        # Eventos ocorridos entre duas gravações não são descartados ao sair.
        if self.pending:
            self._write(None)
