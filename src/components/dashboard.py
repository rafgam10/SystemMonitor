from typing import Mapping, Sequence

from rich.align import Align
from rich.console import Console, ConsoleOptions, Group, RenderableType, RenderResult
from rich.layout import Layout
from rich.styled import Styled
from rich.text import Text

from src.components.network import Network_Custom
from src.components.painel import Painel, Painel_Custom
from src.components.progress import Progress_Custom
from src.components.tables import history_table
from src.monitors.network import NetworkRates
from src.services.alerts import AlertEvent, AlertLevel, COMPONENT_LABELS, LEVEL_LABELS
from src.services.collector import MetricSnapshot
from src.storage.models import SystemMetric
from src.utils.colors import COLORS
from src.utils.theme import ALERT_COLORS, APP_STYLE, SURFACE_STYLE


class Dashboard:
    def __init__(self, history_interval: float = 5.0):
        self.cpu = Progress_Custom("CPU", 0, color="purple")
        self.ram = Progress_Custom("RAM", 0, color="green")
        self.disk = Progress_Custom("DISK", 0, color="orange")
        self.network = Network_Custom(NetworkRates(None))
        self.history_interval = history_interval
        self.snapshot: MetricSnapshot | None = None
        self.levels: dict[str, AlertLevel] = {
            name: "normal" for name in COMPONENT_LABELS
        }
        self.history: tuple[SystemMetric, ...] = ()
        self.events: tuple[AlertEvent, ...] = ()
        self.storage_error: str | None = None

    def atualizar(
        self,
        snapshot: MetricSnapshot,
        levels: Mapping[str, AlertLevel],
        history: Sequence[SystemMetric],
        events: Sequence[AlertEvent],
        storage_error: str | None,
    ) -> None:
        colors = {"cpu": "purple", "ram": "green", "disk": "orange"}
        values = {
            "cpu": snapshot.cpu_percent,
            "ram": snapshot.memory_percent,
            "disk": snapshot.disk_percent,
        }
        for name, component in (("cpu", self.cpu), ("ram", self.ram), ("disk", self.disk)):
            level = levels[name]
            color = {"warning": "yellow", "critical": "red"}.get(level, colors[name])
            value = values[name]
            if value is not None:
                component.atualizar(value, color=color)
        self.network.atualizar(snapshot.network)
        self.levels = dict(levels)
        self.history = tuple(history)
        self.events = tuple(events)
        self.storage_error = storage_error
        self.snapshot = snapshot

    def _status(self, compact: bool) -> Painel_Custom:
        disk: RenderableType = self.disk
        if self.snapshot is not None and self.snapshot.disk_percent is None:
            disk = Text("DISK  indisponível", style=COLORS["comment"])
        return Painel_Custom(
            "Status", "cyan", 0 if compact else 1, 1,
            conteudo=Group(self.cpu, self.ram, disk, self.network, fit=False),
        )

    def _alert_summary(self) -> Text:
        text = Text()
        for component, level in self.levels.items():
            if level == "normal":
                continue
            if text.plain:
                text.append(" · ")
            text.append(
                f"{COMPONENT_LABELS[component]}: {LEVEL_LABELS[level]}",
                style=ALERT_COLORS[level],
            )
        return text if text.plain else Text(
            "Nenhum alerta ativo", style=COLORS["green"]
        )

    def _alerts(self, height: int):
        summary = self._alert_summary()
        summary.no_wrap = True
        summary.overflow = "ellipsis"
        if height < 3:
            return summary
        items = [summary]
        for event in self.events[:max(0, height - 3)]:
            items.append(
                Text(
                    f"{event.recorded_at:%H:%M:%S} "
                    f"{COMPONENT_LABELS[event.component]}: {LEVEL_LABELS[event.level]}",
                    style=ALERT_COLORS[event.level],
                    no_wrap=True,
                    overflow="ellipsis",
                )
            )
        color = "red" if "critical" in self.levels.values() else (
            "yellow" if "warning" in self.levels.values() else "green"
        )
        return Painel_Custom("Alertas", color, 0, 1, conteudo=Group(*items))

    def _history(self, height: int, width: int):
        if height < 4:
            return Text(
                "Histórico indisponível" if self.storage_error else
                f"Histórico: {len(self.history)} amostras recentes",
                style=COLORS["yellow"] if self.storage_error else COLORS["comment"],
                no_wrap=True,
                overflow="ellipsis",
            )
        if self.storage_error:
            content: RenderableType = Text(self.storage_error, style=COLORS["yellow"])
        elif not self.history:
            content = Text("Nenhuma amostra salva ainda.", style=COLORS["comment"])
        else:
            content = history_table(
                self.history,
                limit=min(8, height - 3),
                include_network=width >= 90,
                short_time=True,
            )
        return Painel_Custom("Histórico", "purple", 0, 0, conteudo=content)

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        width = options.max_width
        height = options.height or console.height
        if width < 40 or height < 12:
            yield Styled(
                Text("SystemMonitor: aumente o terminal para pelo menos 40×12."),
                APP_STYLE,
            )
            return

        layout = Layout(name="raiz")
        header_height = 5 if height >= 28 else 3
        if height < 24:
            alert_height = 3 if height >= 20 else 1
            history_height = height - header_height - 6 - alert_height - 1
            layout.split_column(
                Layout(Painel(compact=True), name="top", size=header_height),
                Layout(self._status(True), name="status", size=6),
                Layout(self._alerts(alert_height), name="alertas", size=alert_height),
                Layout(self._history(history_height, width), name="historico", ratio=1),
                Layout(name="rodape", size=1),
            )
        else:
            wide = width >= 110
            body_height = 10 if wide else 14
            history_height = height - header_height - body_height - 1
            layout.split_column(
                Layout(Painel(compact=header_height == 3), name="top", size=header_height),
                Layout(name="body", size=body_height),
                Layout(self._history(history_height, width), name="historico", ratio=1),
                Layout(name="rodape", size=1),
            )
            status = Layout(
                Align(self._status(False), vertical="top"),
                name="status", size=None if wide else 8, ratio=3,
            )
            alerts = Layout(
                self._alerts(10 if wide else 6), name="alertas",
                size=None if wide else 6, ratio=2,
            )
            if wide:
                layout["body"].split_row(status, alerts)
            else:
                layout["body"].split_column(status, alerts)

        footer = (
            "Histórico indisponível: confira o banco e as migrações"
            if self.storage_error else
            f"Ctrl+C sair · UTC · histórico a cada {self.history_interval:g}s"
        )
        layout["rodape"].update(
            Text(footer, style=SURFACE_STYLE, no_wrap=True, overflow="ellipsis")
        )
        yield Styled(layout, APP_STYLE)
