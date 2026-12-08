from rich.console import Console
from rich.terminal_theme import TerminalTheme
from rich.theme import Theme

from src.utils.colors import COLORS


APP_STYLE = f'{COLORS["foreground"]} on {COLORS["background"]}'
SURFACE_STYLE = f'{COLORS["foreground"]} on {COLORS["surface"]}'
ALERT_COLORS = {
    "normal": COLORS["green"],
    "warning": COLORS["yellow"],
    "critical": COLORS["red"],
}

DRACULA = Theme(
    {
        "app": APP_STYLE,
        "surface": SURFACE_STYLE,
        "title": f'bold {COLORS["purple"]}',
        "muted": COLORS["comment"],
        "cpu": COLORS["purple"],
        "ram": COLORS["green"],
        "disk": COLORS["orange"],
        "network": COLORS["cyan"],
        "alert.normal": COLORS["green"],
        "alert.warning": COLORS["yellow"],
        "alert.critical": f'bold {COLORS["red"]}',
    }
)


def _rgb(name: str) -> tuple[int, int, int]:
    color = COLORS[name].lstrip("#")
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16))


DRACULA_TERMINAL = TerminalTheme(
    _rgb("background"),
    _rgb("foreground"),
    [_rgb(name) for name in (
        "background", "red", "green", "yellow", "purple", "pink", "cyan", "foreground"
    )],
    [_rgb(name) for name in (
        "comment", "red", "green", "orange", "purple", "pink", "cyan", "foreground"
    )],
)


def create_console(**kwargs) -> Console:
    return Console(theme=DRACULA, **kwargs)
