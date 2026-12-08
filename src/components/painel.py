from rich.align import Align
from rich.panel import Panel
from rich.text import Text

from src.utils.colors import COLORS
from src.utils.theme import APP_STYLE, SURFACE_STYLE


class Painel:
    def __init__(self, compact: bool = False):
        self.compact = compact

    def __rich__(self):
        return Panel(
            Align.center(
                Text("SystemMonitor v0.1.0", style=f'bold {COLORS["purple"]}')
            ),
            border_style=COLORS["cyan"],
            style=SURFACE_STYLE,
            padding=(0 if self.compact else 1, 2),
        )


class Painel_Custom:
    def __init__(
        self, texto: str, color: str, height: int, width: int, conteudo=""
    ):
        self.texto = texto
        self.color = color
        self.padding = (height, width)
        self.conteudo = conteudo

    def __rich__(self):
        return Panel(
            self.conteudo,
            title=Text(self.texto, style=f'bold {COLORS[self.color]}'),
            border_style=COLORS[self.color],
            style=APP_STYLE,
            padding=self.padding,
        )
