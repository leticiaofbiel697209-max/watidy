import sqlite3
from pathlib import Path
from typing import Iterable, Dict, Any
from .config import get_settings


def get_db_path() -> Path:
    path = Path(get_settings().database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS watidy_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                received_at TEXT NOT NULL,
                event_datetime TEXT,
                phone TEXT,
                customer_name TEXT,
                message TEXT,
                tag TEXT,
                crm_stage TEXT,
                raw_payload TEXT NOT NULL,
                customer_id TEXT,
                seller_id TEXT,
                seller_name TEXT,
                status TEXT NOT NULL DEFAULT 'received',
                error TEXT
            );

            CREATE TABLE IF NOT EXISTS customer_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER,
                customer_id TEXT,
                phone TEXT,
                customer_name TEXT,
                message TEXT,
                seller_id TEXT,
                seller_name TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(event_id) REFERENCES watidy_events(id)
            );

            CREATE TABLE IF NOT EXISTS seller_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER,
                seller_id TEXT,
                seller_name TEXT,
                phone TEXT,
                customer_name TEXT,
                message TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                FOREIGN KEY(event_id) REFERENCES watidy_events(id)
            );
            """
        )


def execute(sql: str, params: Iterable[Any] = ()) -> int:
    with connect() as conn:
        cur = conn.execute(sql, tuple(params))
        conn.commit()
        return int(cur.lastrowid)


def query(sql: str, params: Iterable[Any] = ()) -> list[Dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(row) for row in rows]
