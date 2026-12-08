from rich.progress import Progress, BarColumn, TaskProgressColumn, TextColumn

from src.utils.colors import COLORS


class Progress_Custom:
    def __init__(self, text: str, value: int | float, color: str = "foreground"):
        self.color = color
        style = COLORS[color]
        self.label_column = TextColumn("{task.description}", style=style)
        self.bar_column = BarColumn(
            style=COLORS["surface"],
            complete_style=style,
            finished_style=style,
            pulse_style=style,
        )
        self.percentage_column = TaskProgressColumn(
            text_format="{task.percentage:>3.0f}%",
            style=style,
            markup=False,
        )
        self.progress = Progress(
            self.label_column,
            self.bar_column,
            self.percentage_column,
            expand=True,
        )

        self.task_id = self.progress.add_task(
            text,
            total=100,
        )
        self.progress.update(
            self.task_id,
            completed=value,
        )

    def __rich__(self):
        return self.progress

    def atualizar(self, value: int | float, color: str | None = None):
        style = COLORS[color if color is not None else self.color]
        self.label_column.style = style
        self.bar_column.complete_style = style
        self.bar_column.finished_style = style
        self.bar_column.pulse_style = style
        self.percentage_column.style = style
        self.progress.update(
            self.task_id,
            completed=value,
        )
