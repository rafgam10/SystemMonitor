from dataclasses import dataclass
from datetime import datetime
from typing import Generator, Iterable, cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session as OrmSession, sessionmaker

from src.services.alerts import AlertEvent, AlertLevel
from src.services.collector import MetricSnapshot
from src.storage.database import Session
from src.storage.models import SystemAlert, SystemMetric
from src.utils.dates import as_utc


@dataclass(frozen=True)
class MetricStatistics:
    name: str
    count: int
    minimum: float | None
    average: float | None
    maximum: float | None


METRIC_FIELDS = (
    "cpu_percent", "memory_percent", "disk_percent",
    "network_received_bps", "network_sent_bps",
)


def period_conditions(model, start: datetime | None, end: datetime | None) -> list:
    conditions = []
    if start is not None:
        conditions.append(model.recorded_at >= as_utc(start))
    if end is not None:
        conditions.append(model.recorded_at < as_utc(end))
    return conditions


class HistoryRepository:
    def __init__(self, sessions: sessionmaker[OrmSession] | None = None):
        self.sessions = sessions if sessions is not None else Session

    def save(
        self,
        snapshot: MetricSnapshot | None,
        events: Iterable[AlertEvent] = (),
    ) -> None:
        with self.sessions.begin() as session:
            if snapshot is not None:
                network = snapshot.network
                measured = network.interface is not None and network.ready
                session.add(
                    SystemMetric(
                        recorded_at=as_utc(snapshot.recorded_at),
                        cpu_percent=snapshot.cpu_percent,
                        memory_percent=snapshot.memory_percent,
                        disk_percent=snapshot.disk_percent,
                        network_received_bps=network.received if measured else None,
                        network_sent_bps=network.sent if measured else None,
                        network_interface=network.interface,
                    )
                )
            for event in events:
                # A chave estável evita duplicação se um lote precisar ser reenviado.
                session.merge(
                    SystemAlert(
                        id=event.id,
                        recorded_at=as_utc(event.recorded_at),
                        component=event.component,
                        level=event.level,
                        previous_level=event.previous_level,
                        value=event.value,
                        threshold=event.threshold,
                    )
                )

    def recent_metrics(
        self, limit: int = 8, start: datetime | None = None, end: datetime | None = None
    ) -> list[SystemMetric]:
        if limit <= 0:
            raise ValueError("O limite do histórico deve ser positivo.")
        statement = (
            select(SystemMetric)
            .where(*period_conditions(SystemMetric, start, end))
            .order_by(SystemMetric.recorded_at.desc(), SystemMetric.id.desc())
            .limit(limit)
        )
        with self.sessions() as session:
            return list(session.scalars(statement))

    def iter_metrics(
        self, start: datetime | None = None, end: datetime | None = None
    ) -> Generator[SystemMetric, None, None]:
        statement = (
            select(SystemMetric)
            .where(*period_conditions(SystemMetric, start, end))
            .order_by(SystemMetric.recorded_at, SystemMetric.id)
            .execution_options(yield_per=500)
        )
        with self.sessions() as session:
            yield from session.scalars(statement)

    def iter_alerts(
        self, start: datetime | None = None, end: datetime | None = None
    ) -> Generator[AlertEvent, None, None]:
        statement = (
            select(SystemAlert)
            .where(*period_conditions(SystemAlert, start, end))
            .order_by(SystemAlert.recorded_at, SystemAlert.id)
            .execution_options(yield_per=500)
        )
        with self.sessions() as session:
            for row in session.scalars(statement):
                yield self._event(row)

    def recent_alerts(
        self, limit: int = 8, start: datetime | None = None, end: datetime | None = None
    ) -> list[AlertEvent]:
        if limit <= 0:
            raise ValueError("O limite dos alertas deve ser positivo.")
        statement = (
            select(SystemAlert)
            .where(*period_conditions(SystemAlert, start, end))
            .order_by(SystemAlert.recorded_at.desc(), SystemAlert.id.desc())
            .limit(limit)
        )
        with self.sessions() as session:
            return [self._event(row) for row in session.scalars(statement)]

    def statistics(
        self, start: datetime | None = None, end: datetime | None = None
    ) -> list[MetricStatistics]:
        expressions = []
        for name in METRIC_FIELDS:
            column = getattr(SystemMetric, name)
            expressions.extend(
                [func.count(column), func.min(column), func.avg(column), func.max(column)]
            )
        with self.sessions() as session:
            row = session.execute(
                select(*expressions).where(
                    *period_conditions(SystemMetric, start, end)
                )
            ).one()
        return [
            MetricStatistics(name, *row[index * 4:index * 4 + 4])
            for index, name in enumerate(METRIC_FIELDS)
        ]

    def alert_counts(
        self, start: datetime | None = None, end: datetime | None = None
    ) -> dict[str, int]:
        with self.sessions() as session:
            rows = session.execute(
                select(SystemAlert.level, func.count())
                .where(*period_conditions(SystemAlert, start, end))
                .group_by(SystemAlert.level)
            )
            counts = {level: 0 for level in ("normal", "warning", "critical")}
            counts.update({level: count for level, count in rows})
            return counts

    def latest_levels(self) -> dict[str, AlertLevel]:
        levels: dict[str, AlertLevel] = {}
        with self.sessions() as session:
            for component in ("cpu", "ram", "disk"):
                level = session.scalar(
                    select(SystemAlert.level)
                    .where(SystemAlert.component == component)
                    .order_by(SystemAlert.recorded_at.desc(), SystemAlert.id.desc())
                    .limit(1)
                )
                levels[component] = cast(AlertLevel, level or "normal")
        return levels

    @staticmethod
    def _event(row: SystemAlert) -> AlertEvent:
        return AlertEvent(
            id=row.id,
            component=row.component,
            level=cast(AlertLevel, row.level),
            previous_level=cast(AlertLevel, row.previous_level),
            value=row.value,
            threshold=row.threshold,
            recorded_at=row.recorded_at,
        )
