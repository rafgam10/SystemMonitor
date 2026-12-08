from datetime import datetime, timezone


def utc_now() -> datetime:
    """UTC sem offset, compatível com as colunas DateTime do SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def as_utc(value: datetime) -> datetime:
    """Datas sem fuso são interpretadas como UTC."""
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def timestamp(value: datetime | None) -> str:
    return as_utc(value).isoformat(timespec="seconds") + "Z" if value else ""
