from sqlalchemy.engine import Engine

from app.db.base import Base
from app.db.session import engine as default_engine


def init_db(target_engine: Engine | None = None) -> None:
    """Register all ORM models and create missing database tables."""
    # Import models so SQLAlchemy registers them on Base.metadata before create_all.
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine or default_engine)
