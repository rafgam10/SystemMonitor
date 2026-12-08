from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from typing import Literal, Mapping
from uuid import uuid4

from src.services.collector import MetricSnapshot


AlertLevel = Literal["normal", "warning", "critical"]
COMPONENT_LABELS = {"cpu": "CPU", "ram": "RAM", "disk": "DISK"}
LEVEL_LABELS = {"normal": "RECUPERADO", "warning": "AVISO", "critical": "CRÍTICO"}


@dataclass(frozen=True)
class AlertRule:
    warning: float = 80.0
    critical: float = 90.0
    confirmation_seconds: float = 5.0
    recovery_margin: float = 5.0

    def __post_init__(self) -> None:
        values = (
            self.warning, self.critical, self.confirmation_seconds, self.recovery_margin
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("Os limites dos alertas devem ser finitos.")
        if not 0 <= self.recovery_margin < self.warning < self.critical <= 100:
            raise ValueError(
                "Use 0 <= margem de recuperação < aviso < crítico <= 100."
            )
        if self.confirmation_seconds < 0:
            raise ValueError("O tempo de confirmação não pode ser negativo.")


@dataclass(frozen=True)
class AlertEvent:
    component: str
    level: AlertLevel
    previous_level: AlertLevel
    value: float
    threshold: float
    recorded_at: datetime
    id: str = field(default_factory=lambda: uuid4().hex)


@dataclass
class _State:
    level: AlertLevel = "normal"
    timers: dict[str, float | None] = field(default_factory=dict)


class AlertManager:
    def __init__(
        self,
        rules: Mapping[str, AlertRule] | None = None,
        initial_levels: Mapping[str, AlertLevel] | None = None,
    ):
        self.rules = dict(rules) if rules is not None else {
            name: AlertRule() for name in COMPONENT_LABELS
        }
        if set(self.rules) != set(COMPONENT_LABELS):
            raise ValueError("Configure regras para cpu, ram e disk.")
        self._states = {name: _State() for name in self.rules}
        for name, level in (initial_levels or {}).items():
            if name not in self._states or level not in LEVEL_LABELS:
                raise ValueError("Estado inicial de alerta inválido.")
            self._states[name].level = level

    @property
    def levels(self) -> dict[str, AlertLevel]:
        return {name: state.level for name, state in self._states.items()}

    def evaluate(self, snapshot: MetricSnapshot) -> list[AlertEvent]:
        values = {
            "cpu": snapshot.cpu_percent,
            "ram": snapshot.memory_percent,
            "disk": snapshot.disk_percent,
        }
        events = []
        for name, value in values.items():
            state = self._states[name]
            rule = self.rules[name]
            if value is None or not isfinite(value) or not 0 <= value <= 100:
                # Uma falha de coleta não significa recuperação.
                state.timers.clear()
                continue

            conditions = {
                "warning": value >= rule.warning,
                "critical": value >= rule.critical,
                "below_warning": value < rule.warning - rule.recovery_margin,
                "below_critical": value < rule.critical - rule.recovery_margin,
            }
            for timer, condition in conditions.items():
                if not condition:
                    state.timers[timer] = None
                elif state.timers.get(timer) is None:
                    state.timers[timer] = snapshot.sampled_at

            def confirmed(timer: str) -> bool:
                since = state.timers.get(timer)
                return (
                    since is not None
                    and snapshot.sampled_at - since >= rule.confirmation_seconds
                )

            target = state.level
            if state.level == "critical":
                if confirmed("below_warning"):
                    target = "normal"
                elif confirmed("below_critical"):
                    target = "warning"
            elif confirmed("critical"):
                target = "critical"
            elif state.level == "normal" and confirmed("warning"):
                target = "warning"
            elif state.level == "warning" and confirmed("below_warning"):
                target = "normal"

            if target == state.level:
                continue

            threshold = rule.critical if target == "critical" else rule.warning
            if target == "normal":
                threshold = rule.warning - rule.recovery_margin
            elif state.level == "critical":
                threshold = rule.critical - rule.recovery_margin
            events.append(
                AlertEvent(
                    component=name,
                    level=target,
                    previous_level=state.level,
                    value=value,
                    threshold=threshold,
                    recorded_at=snapshot.recorded_at,
                )
            )
            state.level = target

        return events
