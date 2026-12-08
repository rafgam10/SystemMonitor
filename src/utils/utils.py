"""Construção dos comandos e conversão dos argumentos da CLI."""

import argparse
from datetime import datetime
from math import isfinite
from pathlib import Path

from src.utils.dates import as_utc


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
        raise argparse.ArgumentTypeError(
            "Use uma data ISO, como 2026-12-08T12:00:00Z."
        ) from error


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="SystemMonitor — monitor Linux com tema Dracula."
    )
    commands = parser.add_subparsers(dest="command")
    monitor = commands.add_parser("monitor", help="Exibir o monitor em tempo real.")
    monitor.add_argument(
        "--interface", help="Interface de rede; padrão: seleção automática."
    )
    monitor.add_argument(
        "--intervalo-historico", type=_positive, default=5.0, metavar="SEGUNDOS"
    )
    monitor.add_argument("--confirmacao", type=float, default=5.0, metavar="SEGUNDOS")
    monitor.add_argument(
        "--margem-recuperacao", type=float, default=5.0, metavar="PONTOS"
    )
    for name in ("cpu", "ram", "disco"):
        monitor.add_argument(
            f"--aviso-{name}", type=float, default=80.0, metavar="PERCENTUAL"
        )
        monitor.add_argument(
            f"--critico-{name}", type=float, default=90.0, metavar="PERCENTUAL"
        )

    history = commands.add_parser(
        "historico", help="Consultar as últimas amostras salvas."
    )
    report = commands.add_parser("relatorio", help="Exportar relatório CSV ou HTML.")
    for command in (history, report):
        command.add_argument(
            "--inicio", type=_date, help="Data ISO em UTC; incluída no período."
        )
        command.add_argument(
            "--fim", type=_date, help="Data ISO em UTC; excluída do período."
        )
    history.add_argument("--limite", type=int, default=20)
    report.add_argument("--formato", choices=("csv", "html"), default="html")
    report.add_argument(
        "--saida", type=Path,
        help="Arquivo novo; não sobrescreve arquivos existentes.",
    )
    return parser
