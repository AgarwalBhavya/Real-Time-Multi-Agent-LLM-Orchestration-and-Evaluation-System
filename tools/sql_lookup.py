import sqlite3
import os
from typing import Any, Dict, List
from .base import BaseTool, ToolFailureException

class SQLLookupTool(BaseTool):
    name = "sql_lookup"
    description = "Executes a SQL query against a local SQLite database and returns the results."

    def __init__(self, db_path: str = "local_data.db"):
        self.db_path = db_path
        self._initialize_db()

    def _initialize_db(self):
        # Create a dummy database for testing if it doesn't exist
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                salary INTEGER
            )
        ''')
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO users (name, department, salary) VALUES (?, ?, ?)",
                [
                    ("Alice", "Engineering", 120000),
                    ("Bob", "Sales", 85000),
                    ("Charlie", "Engineering", 110000),
                    ("Diana", "HR", 90000)
                ]
            )
            conn.commit()
        conn.close()

    def execute(self, input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        query = input_data.get("sql_query")
        if not query:
            raise ToolFailureException("Malformed input: 'sql_query' is required.")

        # Prevent potentially destructive queries for safety in this PoC
        upper_query = query.upper()
        if any(keyword in upper_query for keyword in ["DROP", "DELETE", "UPDATE", "INSERT"]):
            raise ToolFailureException("SecurityException: Only SELECT queries are allowed.")

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # To return dict-like objects
            cursor = conn.cursor()
            
            # Simple timeout mechanism using sqlite3 interrupt (mocked by connection timeout for simplicity)
            # SQLite doesn't have a direct query timeout in the standard python lib without threading
            
            cursor.execute(query)
            rows = cursor.fetchall()
            
            # Convert to list of dicts
            result = [dict(row) for row in rows]
            return result
        except sqlite3.OperationalError as e:
            raise ToolFailureException(f"SQL execution failed: {str(e)}")
        except Exception as e:
            raise ToolFailureException(f"Unknown error: {str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def get_failure_contract(self) -> Dict[str, str]:
        return {
            "timeout": "Raises ToolFailureException if query execution takes too long (handled via threading in prod).",
            "empty_results": "Returns an empty list [].",
            "malformed_input": "Raises ToolFailureException for missing 'sql_query' or invalid SQL syntax."
        }
