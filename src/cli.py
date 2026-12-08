import argparse
from datetime import datetime
from math import isfinite
from pathlib import Path
import sys
from time import sleep
from typing import Sequence

from rich.live import Live
from rich.text import Text
from sqlalchemy.exc import SQLAlchemyError

from src.components.dashboard import Dashboard
from src.components.painel import Painel_Custom
from src.components.tables import history_table
from src.core.config import PROJECT_ROOT
from src.monitors.network import NETWORK
from src.services.alerts import AlertRule
from src.services.collector import Collector
from src.services.monitor import HISTORY_ERROR, MonitorSession
from src.services.reports import ReportService
from src.storage.history import HistoryRepository
from src.utils.colors import COLORS
from src.utils.dates import as_utc, utc_now
from src.utils.theme import create_console


console = create_console()


def _positive(value: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Informe um número positivo.") from error
    if not isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Informe um número positivo e finito.")
    return number


def _date(value: str) -> datetime:
    try:
        return as_utc(datetime.fromisoformat(value))
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use uma data ISO, como 2026-12-08T12:00:00Z.") from error


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SystemMonitor — monitor Linux com tema Dracula.")
    commands = parser.add_subparsers(dest="command")
    monitor = commands.add_parser("monitor", help="Exibir o monitor em tempo real.")
    monitor.add_argument("--interface", help="Interface de rede; padrão: seleção automática.")
    monitor.add_argument("--intervalo-historico", type=_positive, default=5.0, metavar="SEGUNDOS")
    monitor.add_argument("--confirmacao", type=float, default=5.0, metavar="SEGUNDOS")
    monitor.add_argument("--margem-recuperacao", type=float, default=5.0, metavar="PONTOS")
    for name in ("cpu", "ram", "disco"):
        monitor.add_argument(f"--aviso-{name}", type=float, default=80.0, metavar="PERCENTUAL")
        monitor.add_argument(f"--critico-{name}", type=float, default=90.0, metavar="PERCENTUAL")

    history = commands.add_parser("historico", help="Consultar as últimas amostras salvas.")
    report = commands.add_parser("relatorio", help="Exportar relatório CSV ou HTML.")
    for command in (history, report):
        command.add_argument("--inicio", type=_date, help="Data ISO em UTC; incluída no período.")
        command.add_argument("--fim", type=_date, help="Data ISO em UTC; excluída do período.")
    history.add_argument("--limite", type=int, default=20)
    report.add_argument("--formato", choices=("csv", "html"), default="html")
    report.add_argument("--saida", type=Path, help="Arquivo novo; não sobrescreve arquivos existentes.")
    return parser


def run_monitor(
    collector: Collector,
    repository: HistoryRepository,
    rules: dict[str, AlertRule] | None = None,
    history_interval: float = 5.0,
) -> int:
    session = MonitorSession(collector, repository, rules, history_interval)
    dashboard = Dashboard(history_interval)
    try:
        with Live(
            dashboard, console=console, refresh_per_second=4,
            screen=console.is_terminal,
        ):
            while True:
                snapshot = session.tick()
                dashboard.atualizar(
                    snapshot, session.alerts.levels, session.history,
                    list(session.events), session.storage_error,
                )
                sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        session.close()
    if session.storage_error:
        console.print(Text(session.storage_error, style=COLORS["yellow"]))
    if session.pending:
        console.print(
            Text(
                f"{len(session.pending)} evento(s) não puderam ser gravados.",
                style=COLORS["red"],
            )
        )
        return 1
    return 0


def cli(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    # Sem subcomando, mantém a forma original: python run.py.
    if not args or (args[0].startswith("-") and args[0] not in ("-h", "--help")):
        args.insert(0, "monitor")
    parser = _parser()
    options = parser.parse_args(args)
    repository = HistoryRepository()
    try:
        if options.command == "monitor":
            rules = {
                key: AlertRule(
                    warning=getattr(options, f"aviso_{flag}"),
                    critical=getattr(options, f"critico_{flag}"),
                    confirmation_seconds=options.confirmacao,
                    recovery_margin=options.margem_recuperacao,
                )
                for key, flag in (("cpu", "cpu"), ("ram", "ram"), ("disk", "disco"))
            }
            return run_monitor(
                Collector(network=NETWORK(options.interface)),
                repository, rules, options.intervalo_historico,
            )

        if options.inicio and options.fim and options.inicio >= options.fim:
            parser.error("--inicio deve ser anterior a --fim.")
        end = options.fim or utc_now()
        if options.command == "historico":
            if not 1 <= options.limite <= 1000:
                parser.error("--limite deve estar entre 1 e 1000.")
            rows = repository.recent_metrics(
                options.limite, start=options.inicio, end=end
            )
            console.print(
                Painel_Custom(
                    "Histórico (UTC)", "purple", 1, 1,
                    conteudo=history_table(rows, limit=options.limite)
                    if rows else Text("Nenhuma amostra no período."),
                )
            )
            return 0

        path = options.saida or (
            PROJECT_ROOT / "reports" /
            f"systemmonitor-{utc_now():%Y%m%d-%H%M%S-%f}.{options.formato}"
        )
        ReportService(repository).generate(
            path, options.formato, start=options.inicio, end=end
        )
        console.print(Text(f"Relatório salvo em: {path.resolve()}", style=COLORS["green"]))
        return 0
    except SQLAlchemyError:
        console.print(Text(HISTORY_ERROR, style=COLORS["red"]))
        return 1
    except (OSError, ValueError) as error:
        console.print(Text(f"Não foi possível concluir: {error}", style=COLORS["red"]))
        return 1
