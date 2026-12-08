def format_rate(value: float | None) -> str:
    if value is None:
        return "—"
    for unit in ("B/s", "KiB/s", "MiB/s"):
        if value < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GiB/s"


def format_percent(value: float | None) -> str:
    return "—" if value is None else f"{value:.1f}%"
