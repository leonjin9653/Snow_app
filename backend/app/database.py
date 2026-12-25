import os

from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv()

pool = ConnectionPool(
    os.environ["DATABASE_URL"],
    min_size=1,
    max_size=5,
    open=False,                      
    kwargs={"row_factory": dict_row},
)


def get_conn():
    """FastAPI dependency: lends a route one pooled connection for the request."""
    with pool.connection() as conn:
        yield conn