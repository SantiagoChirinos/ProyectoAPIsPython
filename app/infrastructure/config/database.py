from collections.abc import Generator
from functools import lru_cache

from sqlalchemy.engine import Engine
from sqlmodel import Session, create_engine

from app.infrastructure.config.settings import get_settings


@lru_cache
def get_engine() -> Engine:
    """Create and cache the SQLModel database engine."""
    return create_engine(get_settings().database_url, echo=False)


def get_session() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    with Session(get_engine()) as session:
        yield session
