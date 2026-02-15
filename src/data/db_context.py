import sqlite3
import os
from contextlib import contextmanager
from typing import Generator

class DbContext:
    def __init__(self, db_path: str = "bashmaqawal.db"):
        self.db_path = db_path

    def get_connection(self) -> sqlite3.Connection:
        """Creates a new database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row  # Return rows as dict-like objects
        return conn

    @contextmanager
    def session(self) -> Generator[sqlite3.Cursor, None, None]:
        """
        Context manager for atomic database transactions.
        Commits on success, rolls back on exception.
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
