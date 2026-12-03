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
    driver = get_odbc_driver()
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={os.getenv('DB_SERVER')},{os.getenv('DB_PORT')};"
        f"DATABASE={os.getenv('DB_NAME')};"
        f"UID={os.getenv('DB_USER')};"
        f"PWD={os.getenv('DB_PASSWORD')};"
        "Encrypt=no;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)