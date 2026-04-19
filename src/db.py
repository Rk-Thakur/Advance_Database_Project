from contextlib import contextmanager

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool  # pyright: ignore[reportMissingImports]

from . import config


def dsn() -> str:
    return (
        f"host={config.POSTGRES_HOST} port={config.POSTGRES_PORT} "
        f"dbname={config.POSTGRES_DB} user={config.POSTGRES_USER} "
        f"password={config.POSTGRES_PASSWORD}"
    )


_POOL: ConnectionPool | None = None


def _get_pool() -> ConnectionPool:
    global _POOL
    if _POOL is None:
        _POOL = ConnectionPool(
            conninfo=dsn(),
            min_size=1,
            max_size=12,
            kwargs={"row_factory": dict_row},
            open=True,
        )
    return _POOL


@contextmanager
def connection():
    with _get_pool().connection() as conn:
        yield conn
