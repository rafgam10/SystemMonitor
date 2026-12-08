from datetime import datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base
from src.utils.dates import utc_now


class SystemMetric(Base):
    __tablename__ = "system_metrics"
    __table_args__ = (
        CheckConstraint(
            "cpu_percent >= 0 AND cpu_percent <= 100",
            name="ck_system_metrics_cpu_percent",
        ),
        CheckConstraint(
            "memory_percent >= 0 AND memory_percent <= 100",
            name="ck_system_metrics_memory_percent",
        ),
        CheckConstraint(
            "disk_percent >= 0 AND disk_percent <= 100",
            name="ck_system_metrics_disk_percent",
        ),
        CheckConstraint(
            "network_received_bps >= 0",
            name="ck_system_metrics_network_received_bps",
        ),
        CheckConstraint(
            "network_sent_bps >= 0",
            name="ck_system_metrics_network_sent_bps",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        index=True,
    )
    cpu_percent: Mapped[float] = mapped_column(Float)
    memory_percent: Mapped[float] = mapped_column(Float)
    disk_percent: Mapped[float | None] = mapped_column(Float)
    network_received_bps: Mapped[float | None] = mapped_column(Float)
    network_sent_bps: Mapped[float | None] = mapped_column(Float)
    network_interface: Mapped[str | None] = mapped_column(String(128))


class SystemAlert(Base):
    __tablename__ = "system_alerts"
    __table_args__ = (
        CheckConstraint("component IN ('cpu', 'ram', 'disk')", name="ck_alert_component"),
        CheckConstraint(
            "level IN ('normal', 'warning', 'critical')", name="ck_alert_level"
        ),
        CheckConstraint(
            "previous_level IN ('normal', 'warning', 'critical')",
            name="ck_alert_previous_level",
        ),
        CheckConstraint("value >= 0 AND value <= 100", name="ck_alert_value"),
        CheckConstraint(
            "threshold >= 0 AND threshold <= 100", name="ck_alert_threshold"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(32), primary_key=True, default=lambda: uuid4().hex
    )
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True)
    component: Mapped[str] = mapped_column(String(16))
    level: Mapped[str] = mapped_column(String(16))
    previous_level: Mapped[str] = mapped_column(String(16))
    value: Mapped[float] = mapped_column(Float)
    threshold: Mapped[float] = mapped_column(Float)
