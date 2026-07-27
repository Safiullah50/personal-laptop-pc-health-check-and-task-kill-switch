"""SQLite-backed metric history for charts."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pandas as pd

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "history.db"


class HistoryStore:
    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    cpu REAL NOT NULL,
                    ram_pct REAL NOT NULL,
                    commit_pct REAL NOT NULL,
                    disk_pct REAL NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_samples_ts ON samples(ts)")
            conn.commit()

    def append_snapshot(self, snapshot: dict[str, Any]) -> None:
        ts = snapshot.get("ts") or datetime.now(timezone.utc).isoformat()
        cpu = float(snapshot["cpu"]["percent"])
        ram_pct = float(snapshot["ram"]["percent"])
        commit_pct = float(snapshot["commit"]["percent"])
        disk_pct = float(snapshot.get("disk_percent") or 0.0)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO samples (ts, cpu, ram_pct, commit_pct, disk_pct)
                VALUES (?, ?, ?, ?, ?)
                """,
                (ts, cpu, ram_pct, commit_pct, disk_pct),
            )
            conn.commit()

    def latest(self, n: int = 5) -> pd.DataFrame:
        with self._connect() as conn:
            df = pd.read_sql_query(
                """
                SELECT ts, cpu, ram_pct, commit_pct, disk_pct
                FROM samples
                ORDER BY id DESC
                LIMIT ?
                """,
                conn,
                params=(n,),
            )
        if not df.empty:
            df = df.iloc[::-1].reset_index(drop=True)
        return df

    def since_minutes(self, minutes: int) -> pd.DataFrame:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        cutoff_iso = cutoff.isoformat()
        with self._connect() as conn:
            df = pd.read_sql_query(
                """
                SELECT ts, cpu, ram_pct, commit_pct, disk_pct
                FROM samples
                WHERE ts >= ?
                ORDER BY id ASC
                """,
                conn,
                params=(cutoff_iso,),
            )
        return df

    def prune_older_than_hours(self, hours: int = 24) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM samples WHERE ts < ?", (cutoff.isoformat(),))
            conn.commit()
            return cur.rowcount
