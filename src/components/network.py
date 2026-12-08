from rich.text import Text

from src.monitors.network import NetworkRates
from src.utils.colors import COLORS
from src.utils.formatting import format_rate


class Network_Custom:
    def __init__(self, value: NetworkRates):
        self.texto = Text()
        self.atualizar(value)

    def __rich__(self) -> Text:
        return self.texto

    def atualizar(self, value: NetworkRates) -> None:
        text = Text(style=COLORS["cyan"], no_wrap=True, overflow="ellipsis")
        if value.interface is None:
            text.append("NETWORK  sem interface ativa")
        else:
            text.append(f"NETWORK ({value.interface})  ")
            text.append("↓", style=COLORS["green"])
            received = self._format_rate(value.received) if value.ready else "—"
            sent = self._format_rate(value.sent) if value.ready else "—"
            text.append(f" {received}  ")
            text.append("↑", style=COLORS["red"])
            text.append(f" {sent}")

        self.texto = text

    @staticmethod
    def _format_rate(value: float) -> str:
        return format_rate(value)
