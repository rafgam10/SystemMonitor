from sqlalchemy import String, Integer, Float, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime

from src.storage.database import Base

class Process(Base):
    __tablename__ = "process"
    
    pid: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100))
    cpu: Mapped[float]
    ram: Mapped[float]
    
    date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())