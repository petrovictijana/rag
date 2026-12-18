from contextlib import contextmanager

from sqlalchemy import create_engine, text

from config import db_config

engine = create_engine(db_config.url, pool_pre_ping=True)

@contextmanager
def get_connection():
    with engine.connect() as conn:
        yield conn


def ping() -> bool:
    with engine.connect() as conn:
        return conn.execute(text("SELECT 1")).scalar() == 1
