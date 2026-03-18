import psycopg2
import psycopg2.extras
from config import DB_CONFIG


class DatabaseManager:
    def __init__(self):
        self.connection = None
        self.cursor = None
        self.db_config = DB_CONFIG

    def connect(self):
        self.connection = psycopg2.connect(**self.db_config)
        self.cursor = self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    def disconnect(self):
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        self.cursor = None
        self.connection = None

    def execute_query(self, sql: str, params=None) -> list[dict]:
        self.cursor.execute(sql, params)
        return [dict(row) for row in self.cursor.fetchall()]

    def execute_write(self, sql: str, params=None) -> None:
        self.cursor.execute(sql, params)
        self.connection.commit()
