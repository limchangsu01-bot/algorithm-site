"""SQLite engine and session helpers."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine


def _db_path() -> str:
    raw = os.environ.get("DB_PATH", "data/app.db")
    p = Path(raw)
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)


# `check_same_thread=False` is OK for SQLite in single-process FastAPI
_engine = create_engine(
    f"sqlite:///{_db_path()}",
    connect_args={"check_same_thread": False},
    echo=False,
)


def init_db() -> None:
    """Import models so SQLModel sees them, then create tables."""
    from app import models  # noqa: F401  — registers tables via metaclass

    SQLModel.metadata.create_all(_engine)


def get_session() -> Iterator[Session]:
    with Session(_engine) as session:
        yield session
