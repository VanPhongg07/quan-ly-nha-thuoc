from contextlib import contextmanager
import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    conn_str = (
        f"DRIVER={{{os.getenv('DB_DRIVER', 'ODBC Driver 17 for SQL Server')}}};"
        f"SERVER={os.getenv('DB_SERVER', 'localhost')};"
        f"DATABASE={os.getenv('DB_NAME', 'QuanLyNhaThuoc')};"
        f"UID={os.getenv('DB_USER', 'sa')};"
        f"PWD={os.getenv('DB_PASSWORD', '')};"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)


@contextmanager
def transaction_cursor(connection_factory=None):
    """Mở kết nối CSDL trong một transaction; commit khi thành công và rollback khi có lỗi."""
    factory = connection_factory or get_connection
    conn = factory()
    cursor = None
    try:
        conn.autocommit = False
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
