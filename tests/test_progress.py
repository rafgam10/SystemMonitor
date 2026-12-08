from io import StringIO
import unittest

from rich.color import Color
from rich.console import Console
from rich.segment import Segment

from src.components.progress import Progress_Custom
from src.utils.colors import COLORS


class ProgressComponentTests(unittest.TestCase):
    def render(self, component: Progress_Custom) -> list[Segment]:
        console = Console(
            file=StringIO(), force_terminal=True, color_system="truecolor", width=80
        )
        return list(console.render(component))

    def assert_text_color(
        self, segments: list[Segment], label: str, color: str
    ) -> None:
        labels = [segment for segment in segments if segment.text.strip() == label]
        percentages = [segment for segment in segments if "%" in segment.text]
        self.assertTrue(labels)
        self.assertTrue(percentages)
        for segment in labels + percentages:
            self.assertEqual(
                segment.style.color if segment.style else None,
                Color.parse(COLORS[color]),
            )

    def bar_colors(self, segments: list[Segment]) -> set[Color | None]:
        return {
            segment.style.color if segment.style else None
            for segment in segments
            if any(character in segment.text for character in "━╸╺-")
        }

    def test_component_palette_applies_to_name_bar_and_percentage(self) -> None:
        for label, color in (("CPU", "purple"), ("RAM", "green"), ("DISK", "orange")):
            with self.subTest(label=label):
                component = Progress_Custom(label, 50, color=color)
                segments = self.render(component)
                self.assert_text_color(segments, label, color)
                self.assertEqual(
                    self.bar_colors(segments),
                    {Color.parse(COLORS[color]), Color.parse(COLORS["surface"])},
                )

    def test_full_usage_keeps_component_color(self) -> None:
        for label, color in (("CPU", "purple"), ("RAM", "green"), ("DISK", "orange")):
            with self.subTest(label=label):
                component = Progress_Custom(label, 50, color=color)
                component.atualizar(100)
                segments = self.render(component)
                self.assert_text_color(segments, label, color)
                self.assertEqual(
                    self.bar_colors(segments), {Color.parse(COLORS[color])}
                )

    def test_empty_bar_uses_surface(self) -> None:
        component = Progress_Custom("CPU", 0, color="purple")
        segments = self.render(component)
        self.assert_text_color(segments, "CPU", "purple")
        self.assertEqual(
            self.bar_colors(segments), {Color.parse(COLORS["surface"])}
        )

    def test_updates_preserve_fractional_values_and_palette(self) -> None:
        component = Progress_Custom("CPU", 37.5, color="purple")
        task = component.progress.tasks[0]
        self.assertEqual(task.completed, 37.5)
        component.atualizar(62.5)
        self.assertEqual(task.completed, 62.5)
        self.assert_text_color(self.render(component), "CPU", "purple")

    def test_existing_calls_default_to_foreground(self) -> None:
        component = Progress_Custom("OTHER", 50)
        self.assert_text_color(self.render(component), "OTHER", "foreground")

    def test_red_can_be_selected_explicitly_without_automatic_threshold(self) -> None:
        component = Progress_Custom("ALERT", 95, color="red")
        segments = self.render(component)
        self.assert_text_color(segments, "ALERT", "red")
        self.assertIn(Color.parse(COLORS["red"]), self.bar_colors(segments))


if __name__ == "__main__":
    unittest.main()
