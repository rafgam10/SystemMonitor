import os
from pathlib import Path

from sqlalchemy.engine import URL, make_url


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_database_url() -> URL:
    """Resolve SQLite file paths without opening a connection."""
    default_url = URL.create(
        "sqlite",
        database=str(PROJECT_ROOT / "data" / "systemmonitor.db"),
    )
    url = make_url(os.environ.get("DATABASE_URL") or default_url)

    if url.get_backend_name() == "sqlite" and url.database not in (None, "", ":memory:"):
        path = Path(url.database).expanduser()
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        url = url.set(database=str(path.resolve()))

    return url


class Config:
    URL = get_database_url()
