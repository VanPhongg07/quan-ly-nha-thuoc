import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()

def get_odbc_driver():
    drivers = [d for d in pyodbc.drivers() if 'SQL Server' in d]
    for preferred in ['ODBC Driver 18 for SQL Server', 'ODBC Driver 17 for SQL Server', 'SQL Server']:
        if preferred in drivers:
            return preferred
    return drivers[0] if drivers else 'ODBC Driver 17 for SQL Server'

def get_db_connection():
    server = os.getenv("DB_SERVER", "localhost")
    database = os.getenv("DB_NAME", "QLNHATHUOC")
    conn_str = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"Trusted_Connection=yes;"
        f"TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)