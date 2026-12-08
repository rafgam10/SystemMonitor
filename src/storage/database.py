from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from src.core.config import Config


class Base(DeclarativeBase):
    pass


engine = create_engine(
    Config.URL,
    # Um banco ocupado não deve congelar o monitor por vários segundos.
    connect_args={"timeout": 0.2} if Config.URL.get_backend_name() == "sqlite" else {},
)
Session = sessionmaker(bind=engine)
