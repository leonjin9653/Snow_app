"""Shared test setup. pytest loads this file before any test module."""

import os

# app.database builds its connection pool from DATABASE_URL at import time. The pool
# is never opened in tests, so any well-formed URL will do (CI has no database).
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
