"""Extend metrics and persist alert transitions without deleting existing data."""

from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _metrics_table(extended: bool) -> sa.Table:
    """Descrição estática usada apenas para gerar SQL offline do SQLite."""
    table = sa.Table(
        "system_metrics",
        sa.MetaData(),
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("cpu_percent", sa.Float(), nullable=False),
        sa.Column("memory_percent", sa.Float(), nullable=False),
        sa.CheckConstraint(
            "cpu_percent >= 0 AND cpu_percent <= 100",
            name="ck_system_metrics_cpu_percent",
        ),
        sa.CheckConstraint(
            "memory_percent >= 0 AND memory_percent <= 100",
            name="ck_system_metrics_memory_percent",
        ),
    )
    sa.Index("ix_system_metrics_recorded_at", table.c.recorded_at)
    if extended:
        for name in ("disk_percent", "network_received_bps", "network_sent_bps"):
            table.append_column(sa.Column(name, sa.Float(), nullable=True))
        table.append_column(sa.Column("network_interface", sa.String(128), nullable=True))
        for name, expression in (
            ("disk_percent", "disk_percent >= 0 AND disk_percent <= 100"),
            ("network_received_bps", "network_received_bps >= 0"),
            ("network_sent_bps", "network_sent_bps >= 0"),
        ):
            table.append_constraint(
                sa.CheckConstraint(expression, name=f"ck_system_metrics_{name}")
            )
    return table


def upgrade() -> None:
    copy_from = _metrics_table(False) if op.get_context().as_sql else None
    with op.batch_alter_table("system_metrics", copy_from=copy_from) as batch:
        batch.add_column(sa.Column("disk_percent", sa.Float(), nullable=True))
        batch.add_column(sa.Column("network_received_bps", sa.Float(), nullable=True))
        batch.add_column(sa.Column("network_sent_bps", sa.Float(), nullable=True))
        batch.add_column(sa.Column("network_interface", sa.String(128), nullable=True))
        batch.create_check_constraint(
            "ck_system_metrics_disk_percent",
            "disk_percent >= 0 AND disk_percent <= 100",
        )
        batch.create_check_constraint(
            "ck_system_metrics_network_received_bps", "network_received_bps >= 0"
        )
        batch.create_check_constraint(
            "ck_system_metrics_network_sent_bps", "network_sent_bps >= 0"
        )

    op.create_table(
        "system_alerts",
        sa.Column("id", sa.String(32), nullable=False),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("component", sa.String(16), nullable=False),
        sa.Column("level", sa.String(16), nullable=False),
        sa.Column("previous_level", sa.String(16), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.CheckConstraint(
            "component IN ('cpu', 'ram', 'disk')", name="ck_alert_component"
        ),
        sa.CheckConstraint(
            "level IN ('normal', 'warning', 'critical')", name="ck_alert_level"
        ),
        sa.CheckConstraint(
            "previous_level IN ('normal', 'warning', 'critical')",
            name="ck_alert_previous_level",
        ),
        sa.CheckConstraint("value >= 0 AND value <= 100", name="ck_alert_value"),
        sa.CheckConstraint(
            "threshold >= 0 AND threshold <= 100", name="ck_alert_threshold"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_system_alerts_recorded_at", "system_alerts", ["recorded_at"])


def downgrade() -> None:
    op.drop_index("ix_system_alerts_recorded_at", table_name="system_alerts")
    op.drop_table("system_alerts")
    copy_from = _metrics_table(True) if op.get_context().as_sql else None
    with op.batch_alter_table("system_metrics", copy_from=copy_from) as batch:
        for name in ("disk_percent", "network_received_bps", "network_sent_bps"):
            batch.drop_constraint(f"ck_system_metrics_{name}", type_="check")
        for name in (
            "network_interface", "network_sent_bps", "network_received_bps", "disk_percent"
        ):
            batch.drop_column(name)
