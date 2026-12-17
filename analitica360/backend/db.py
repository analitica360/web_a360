import os
import psycopg
from psycopg.rows import dict_row

def get_connection():
    """Abre una conexión segura a PostgreSQL usando DATABASE_URL."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Falta la variable de entorno DATABASE_URL")
    return psycopg.connect(database_url, row_factory=dict_row)