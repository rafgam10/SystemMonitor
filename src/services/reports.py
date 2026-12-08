from contextlib import closing, contextmanager
import csv
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Iterator, Literal, TextIO

from rich.console import Group
from rich.table import Table
from rich.text import Text

from src.components.painel import Painel_Custom
from src.components.tables import alerts_table, history_table
from src.services.alerts import COMPONENT_LABELS, LEVEL_LABELS
from src.storage.history import HistoryRepository, MetricStatistics
from src.utils.colors import COLORS
from src.utils.dates import as_utc, timestamp, utc_now
from src.utils.formatting import format_percent, format_rate
from src.utils.theme import DRACULA_TERMINAL, create_console


CSV_COLUMNS = (
    "tipo", "inicio_utc", "fim_utc", "horario_utc", "componente", "nivel",
    "nivel_anterior", "valor", "limite", "unidade", "amostras", "minimo", "media",
    "maximo", "cpu_percent", "ram_percent", "disco_percent", "interface",
    "recebido_bps", "enviado_bps", "ocorrencias",
)
METRIC_LABELS = {
    "cpu_percent": ("CPU", "%", "purple"),
    "memory_percent": ("RAM", "%", "green"),
    "disk_percent": ("Disco", "%", "orange"),
    "network_received_bps": ("Rede: recebimento", "B/s", "cyan"),
    "network_sent_bps": ("Rede: envio", "B/s", "cyan"),
}
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SystemMonitor — Relatório</title>
<style>
body {{ background: {background}; color: {foreground}; margin: 1rem; }}
pre {{ font-family: monospace; line-height: 1.4; overflow-x: auto; }}
{stylesheet}
</style>
</head>
<body><pre><code>{code}</code></pre></body>
</html>
"""


def _csv_cell(value):
    # Evita interpretar nomes de interfaces como fórmulas em planilhas.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@contextmanager
def _new_file(path: Path, encoding: str) -> Iterator[TextIO]:
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open("x", encoding=encoding, newline="")
    try:
        with stream:
            yield stream
    except BaseException:
        # Remove somente o arquivo parcial que esta execução acabou de criar.
        path.unlink(missing_ok=True)
        raise


class ReportService:
    def __init__(self, repository: HistoryRepository):
        self.repository = repository

    def generate(
        self,
        path: Path,
        format: Literal["csv", "html"] = "html",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> Path:
        start = as_utc(start) if start is not None else None
        end = as_utc(end) if end is not None else utc_now()
        if start is not None and start >= end:
            raise ValueError("O início deve ser anterior ao fim do período.")
        if format not in ("csv", "html"):
            raise ValueError("Escolha o formato csv ou html.")
        statistics = self.repository.statistics(start, end)
        counts = self.repository.alert_counts(start, end)
        path = Path(path)
        if format == "csv":
            self._csv(path, start, end, statistics, counts)
        else:
            self._html(path, start, end, statistics, counts)
        return path

    def _csv(
        self,
        path: Path,
        start: datetime | None,
        end: datetime,
        statistics: list[MetricStatistics],
        counts: dict[str, int],
    ) -> None:
        with _new_file(path, encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_COLUMNS)
            writer.writeheader()

            def write(row: dict) -> None:
                writer.writerow({key: _csv_cell(value) for key, value in row.items()})

            write({"tipo": "periodo", "inicio_utc": timestamp(start), "fim_utc": timestamp(end)})
            for metric in statistics:
                label, unit, _ = METRIC_LABELS[metric.name]
                write(
                    {
                        "tipo": "resumo", "componente": label, "unidade": unit,
                        "amostras": metric.count, "minimo": metric.minimum,
                        "media": metric.average, "maximo": metric.maximum,
                    }
                )
            for level, count in counts.items():
                write(
                    {
                        "tipo": "contagem_alertas",
                        "nivel": LEVEL_LABELS[level],
                        "ocorrencias": count,
                    }
                )
            with closing(self.repository.iter_metrics(start, end)) as rows:
                for row in rows:
                    write(
                        {
                            "tipo": "amostra", "horario_utc": timestamp(row.recorded_at),
                            "cpu_percent": row.cpu_percent, "ram_percent": row.memory_percent,
                            "disco_percent": row.disk_percent,
                            "interface": row.network_interface,
                            "recebido_bps": row.network_received_bps,
                            "enviado_bps": row.network_sent_bps,
                        }
                    )
            with closing(self.repository.iter_alerts(start, end)) as events:
                for event in events:
                    write(
                        {
                            "tipo": "alerta", "horario_utc": timestamp(event.recorded_at),
                            "componente": COMPONENT_LABELS[event.component],
                            "nivel": LEVEL_LABELS[event.level],
                            "nivel_anterior": LEVEL_LABELS[event.previous_level],
                            "valor": event.value, "limite": event.threshold, "unidade": "%",
                        }
                    )

    def _html(
        self,
        path: Path,
        start: datetime | None,
        end: datetime,
        statistics: list[MetricStatistics],
        counts: dict[str, int],
    ) -> None:
        console = create_console(
            file=StringIO(), record=True, width=120, color_system="truecolor"
        )
        console.print(
            Painel_Custom(
                "SystemMonitor", "purple", 1, 2,
                conteudo=Text(
                    f"Relatório de {timestamp(start) or 'todo o histórico'} "
                    f"até {timestamp(end)}\n"
                    "UTC · início incluído e fim excluído · médias das amostras salvas",
                    style=COLORS["foreground"],
                ),
            )
        )
        table = Table(box=None, expand=True)
        for heading in ("Componente", "Amostras válidas", "Mínimo", "Média", "Máximo"):
            table.add_column(heading)
        for metric in statistics:
            label, unit, color = METRIC_LABELS[metric.name]
            formatter = format_percent if unit == "%" else format_rate
            table.add_row(
                Text(label, style=COLORS[color]),
                str(metric.count),
                formatter(metric.minimum), formatter(metric.average), formatter(metric.maximum),
            )
        console.print(Painel_Custom("Resumo", "cyan", 1, 1, conteudo=table))
        if not statistics[0].count:
            console.print(Text("Nenhuma amostra no período selecionado.", style=COLORS["comment"]))

        events = self.repository.recent_alerts(limit=200, start=start, end=end)
        event_count = sum(counts.values())
        console.print(
            Painel_Custom(
                "Alertas", "red" if counts["critical"] else "yellow", 1, 1,
                conteudo=Group(
                    Text(
                        f'Avisos: {counts["warning"]} · Críticos: {counts["critical"]} · '
                        f'Recuperações: {counts["normal"]}',
                    ),
                    alerts_table(events),
                    Text(
                        f"Exibindo {len(events)} de {event_count} eventos. "
                        "O CSV inclui todos os eventos e amostras do período.",
                        style=COLORS["comment"],
                    ),
                ),
            )
        )
        console.print(
            Painel_Custom(
                "Últimas 12 amostras do período", "purple", 1, 1,
                conteudo=history_table(
                    self.repository.recent_metrics(limit=12, start=start, end=end),
                    limit=12,
                ),
            )
        )
        html = console.export_html(
            theme=DRACULA_TERMINAL, code_format=HTML_TEMPLATE, inline_styles=True
        )
        with _new_file(path, encoding="utf-8") as stream:
            stream.write(html)
