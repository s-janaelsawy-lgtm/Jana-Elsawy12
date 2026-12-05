import mysql.connector
from mysql.connector import Error
from config.database_config import DB_CONFIG


class DatabaseConnection:
    """Singleton (Lab 8): the whole application shares ONE MySQL connection.

    Small additions to the lab version:
    - get_connection() reconnects if the connection was lost.
    - fetch_all / fetch_one / execute are short helpers so the models do not
      repeat the cursor code in every method.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
            cls._instance.connection = None
        return cls._instance

    def __init__(self):
        if self.connection is None:
            self._connect()

    def _connect(self):
        try:
            self.connection = mysql.connector.connect(**DB_CONFIG)
            print(" Connected to MySQL")
        except Error as e:
            print(" ERROR connecting to MySQL:", e)
            self.connection = None

    def get_connection(self):
        if self.connection is None or not self.connection.is_connected():
            self._connect()
        return self.connection

    def _cursor(self, dictionary=False):
        conn = self.get_connection()
        if conn is None:
            raise Exception("Database connection is not available")
        return conn.cursor(dictionary=dictionary)

    def fetch_all(self, sql, params=()):
        cursor = self._cursor(dictionary=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows

    def fetch_one(self, sql, params=()):
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=()):
        """Run INSERT / UPDATE / DELETE and return the new row id."""
        cursor = self._cursor()
        cursor.execute(sql, params)
        new_id = cursor.lastrowid
        cursor.close()
        return new_id
