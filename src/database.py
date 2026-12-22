"""SQLite helpers: connect and insert."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "traffic.db"
SCHEMA = ROOT / "sql" / "schema.sql"
TABLES = {"traffic", "weather", "weather_forecast"}


def connect(path=DB_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA.read_text())
    return conn


def insert(conn, table, row):
    """Insert one dict. Returns 1 if added, 0 if it was already there."""
    if table not in TABLES:
        raise ValueError(f"unknown table: {table}")
    cols = ", ".join(row)
    marks = ", ".join(f":{c}" for c in row)
    # ON CONFLICT skips duplicates but still raises on bad values
    sql = f"INSERT INTO {table} ({cols}) VALUES ({marks}) ON CONFLICT DO NOTHING"
    with conn:
        return conn.execute(sql, row).rowcount
