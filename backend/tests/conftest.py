"""Shared test setup. pytest loads this file before any test module."""

import os
from contextlib import contextmanager

import pytest

# app.database builds its connection pool from DATABASE_URL at import time. The pool
# is never opened in tests, so any well-formed URL will do (CI has no database).
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")


class FakeConn:
    """Stands in for a psycopg connection in autocommit mode.

    Fakes record their "database writes" in plain lists registered with track().
    transaction() behaves like psycopg's: if the block raises, every write made
    inside it is undone, then the error carries on.
    """

    def __init__(self):
        self._tracked = []

    def track(self, writes: list) -> list:
        self._tracked.append(writes)
        return writes

    @contextmanager
    def transaction(self):
        sizes = [len(writes) for writes in self._tracked]
        try:
            yield
        except Exception:
            for writes, size in zip(self._tracked, sizes):
                del writes[size:]
            raise


@pytest.fixture
def fake_conn():
    return FakeConn()
