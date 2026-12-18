from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from config import db_config

engine = create_engine(db_config.url, pool_pre_ping=True)

# fabrika sesija (ORM "EntityManager") — vezana za isti engine/pool
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def get_connection():
    with engine.connect() as conn:
        yield conn


@contextmanager
def get_session():
    """ORM sesija uz automatski commit/rollback/close.

        with get_session() as session:
            session.add(obj)
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def ping() -> bool:
    with engine.connect() as conn:
        return conn.execute(text("SELECT 1")).scalar() == 1
