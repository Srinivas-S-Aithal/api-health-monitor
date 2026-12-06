"""All SQLite code lives here. We use plain sqlite3 (no ORM) so every query is visible."""
import sqlite3
from datetime import datetime, timezone

from app.config import DB_PATH
import os


def get_connection():
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row      # lets us read columns by name
    return conn


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    """Create the two tables if they don't exist yet."""
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS services (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                url             TEXT NOT NULL UNIQUE,
                expected_status INTEGER NOT NULL DEFAULT 200,
                created_at      TEXT NOT NULL
            )""")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS checks (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                service_id       INTEGER NOT NULL,
                status           TEXT NOT NULL,      -- UP, SLOW or DOWN
                status_code      INTEGER,            -- NULL if we got no response
                response_time_ms REAL,               -- NULL if we got no response
                error            TEXT,               -- reason when DOWN
                checked_at       TEXT NOT NULL,
                FOREIGN KEY (service_id) REFERENCES services (id)
            )""")
        # Index makes "latest checks for one service" fast even with many rows
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_checks_service ON checks (service_id, id)"
        )
        conn.commit()
    finally:
        conn.close()


# ---------- services ----------

def add_service(name, url, expected_status=200):
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO services (name, url, expected_status, created_at) VALUES (?, ?, ?, ?)",
            (name, url, expected_status, now()),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_all_services():
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM services ORDER BY id").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_service(service_id):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def delete_service(service_id):
    conn = get_connection()
    try:
        conn.execute("DELETE FROM checks WHERE service_id = ?", (service_id,))
        conn.execute("DELETE FROM services WHERE id = ?", (service_id,))
        conn.commit()
    finally:
        conn.close()


# ---------- checks ----------

def save_check(service_id, result):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO checks
               (service_id, status, status_code, response_time_ms, error, checked_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                service_id,
                result["status"],
                result["status_code"],
                result["response_time_ms"],
                result["error"],
                now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_latest_check(service_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM checks WHERE service_id = ? ORDER BY id DESC LIMIT 1",
            (service_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_history(service_id, limit=20):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM checks WHERE service_id = ? ORDER BY id DESC LIMIT ?",
            (service_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_stats(service_id, limit=100):
    """Summary of the last `limit` checks: uptime % and response time numbers."""
    conn = get_connection()
    try:
        row = conn.execute(
            """SELECT COUNT(*)                                          AS total,
                      SUM(CASE WHEN status != 'DOWN' THEN 1 ELSE 0 END) AS available,
                      AVG(response_time_ms)                             AS avg_ms,
                      MAX(response_time_ms)                             AS max_ms
               FROM (SELECT * FROM checks WHERE service_id = ? ORDER BY id DESC LIMIT ?)""",
            (service_id, limit),
        ).fetchone()
    finally:
        conn.close()

    total = row["total"]
    if total == 0:
        return {"total_checks": 0, "uptime_percent": None,
                "avg_response_ms": None, "max_response_ms": None}

    return {
        "total_checks": total,
        "uptime_percent": round(row["available"] * 100 / total, 2),
        "avg_response_ms": round(row["avg_ms"], 2) if row["avg_ms"] is not None else None,
        "max_response_ms": row["max_ms"],
    }
