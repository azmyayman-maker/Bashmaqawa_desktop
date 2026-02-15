from typing import List, Optional, Any
from src.data.db_context import DbContext

class BaseRepository:
    def __init__(self, context: DbContext):
        self.context = context

    def execute_query(self, query: str, params: tuple = ()) -> List[dict]:
        """Execute a read query and return results as dicts."""
        with self.context.session() as cursor:
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def execute_scalar(self, query: str, params: tuple = ()) -> Any:
        """Execute a query and return the first column of the first row."""
        with self.context.session() as cursor:
            cursor.execute(query, params)
            result = cursor.fetchone()
            return result[0] if result else None

    def execute_non_query(self, query: str, params: tuple = ()) -> None:
        """Execute a write query (Insert, Update, Delete)."""
        with self.context.session() as cursor:
            cursor.execute(query, params)
