from typing import Sequence

from rich.table import Table
from rich.text import Text

from src.services.alerts import AlertEvent, COMPONENT_LABELS, LEVEL_LABELS
from src.storage.models import SystemMetric
from src.utils.colors import COLORS
from src.utils.dates import timestamp
from src.utils.formatting import format_percent, format_rate
from src.utils.theme import ALERT_COLORS


def history_table(
    rows: Sequence[SystemMetric],
    limit: int = 8,
    include_network: bool = True,
    short_time: bool = False,
) -> Table:
    table = Table(box=None, expand=True, padding=(0, 1))
    table.add_column("UTC", style=COLORS["comment"], no_wrap=True)
    table.add_column("CPU", style=COLORS["purple"], justify="right")
    table.add_column("RAM", style=COLORS["green"], justify="right")
    table.add_column("Disco", style=COLORS["orange"], justify="right")
    if include_network:
        table.add_column("↓ Receb.", style=COLORS["cyan"], justify="right")
        table.add_column("↑ Env.", style=COLORS["cyan"], justify="right")
        table.add_column("Interface", style=COLORS["comment"], no_wrap=True)
    for row in rows[:limit]:
        time = (
            row.recorded_at.strftime("%d/%m %H:%M:%S")
            if short_time else timestamp(row.recorded_at)
        )
        cells = [
            time,
            format_percent(row.cpu_percent),
            format_percent(row.memory_percent),
            format_percent(row.disk_percent),
        ]
        if include_network:
            cells.extend(
                [
                    format_rate(row.network_received_bps),
                    format_rate(row.network_sent_bps),
                    row.network_interface or "—",
                ]
            )
        table.add_row(*(Text(cell) for cell in cells))
    return table


def alerts_table(events: Sequence[AlertEvent], limit: int = 200) -> Table:
    table = Table(box=None, expand=True, padding=(0, 1))
    for heading in ("UTC", "Recurso", "Estado", "Valor", "Limite"):
        table.add_column(heading, no_wrap=True)
    for event in events[:limit]:
        table.add_row(
            Text(timestamp(event.recorded_at), style=COLORS["comment"]),
            Text(COMPONENT_LABELS[event.component]),
            Text(LEVEL_LABELS[event.level], style=ALERT_COLORS[event.level]),
            Text(format_percent(event.value)),
            Text(format_percent(event.threshold)),
        )
    return table
