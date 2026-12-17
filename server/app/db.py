"""Database engine and the per-request session."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_size=get_settings().db_pool_size,
        max_overflow=5,
        pool_pre_ping=True,  # replaces connections that died, e.g. after a database restart
        connect_args={"connect_timeout": 5},
    )


def get_db() -> Iterator[Session]:
    """Routes commit explicitly; anything else rolls back."""
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session


Db = Annotated[Session, Depends(get_db)]
