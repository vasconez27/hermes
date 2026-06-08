import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path.home() / ".hermes" / "memory.db"


class Memory:
    def __init__(self, db_path: Path = DB_PATH):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS facts (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                key       TEXT NOT NULL,
                value     TEXT NOT NULL,
                source    TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(key)
            );
            CREATE TABLE IF NOT EXISTS searches (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                query      TEXT NOT NULL,
                results    TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS exchanges (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id   TEXT NOT NULL,
                user_msg     TEXT NOT NULL,
                assistant_msg TEXT NOT NULL,
                created_at   TEXT NOT NULL
            );
        """)
        self.conn.commit()

    # --- facts ---

    def remember(self, key: str, value: str, source: str | None = None) -> None:
        self.conn.execute(
            "INSERT INTO facts (key, value, source, created_at) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value=excluded.value, source=excluded.source, created_at=excluded.created_at",
            (key, value, source, datetime.now().isoformat()),
        )
        self.conn.commit()

    def recall(self, query: str, limit: int = 10) -> list[dict]:
        cur = self.conn.execute(
            "SELECT key, value, source FROM facts"
            " WHERE key LIKE ? OR value LIKE ? LIMIT ?",
            (f"%{query}%", f"%{query}%", limit),
        )
        return [dict(r) for r in cur.fetchall()]

    # --- searches ---

    def save_search(self, query: str, results: list) -> None:
        self.conn.execute(
            "INSERT INTO searches (query, results, created_at) VALUES (?, ?, ?)",
            (query, json.dumps(results), datetime.now().isoformat()),
        )
        self.conn.commit()

    def get_recent_searches(self, limit: int = 5) -> list[dict]:
        cur = self.conn.execute(
            "SELECT query, results FROM searches ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [{"query": r["query"], "results": json.loads(r["results"])} for r in cur.fetchall()]

    # --- conversation history ---

    def add_exchange(self, session_id: str, user_msg: str, assistant_msg: str) -> None:
        self.conn.execute(
            "INSERT INTO exchanges (session_id, user_msg, assistant_msg, created_at)"
            " VALUES (?, ?, ?, ?)",
            (session_id, user_msg, assistant_msg, datetime.now().isoformat()),
        )
        self.conn.commit()

    def get_session_messages(self, session_id: str) -> list[dict]:
        cur = self.conn.execute(
            "SELECT user_msg, assistant_msg FROM exchanges"
            " WHERE session_id = ? ORDER BY created_at",
            (session_id,),
        )
        messages: list[dict] = []
        for row in cur.fetchall():
            messages.append({"role": "user", "content": row["user_msg"]})
            messages.append({"role": "assistant", "content": row["assistant_msg"]})
        return messages

    def list_sessions(self, limit: int = 10) -> list[dict]:
        cur = self.conn.execute(
            "SELECT session_id, MIN(created_at) as started, COUNT(*) as turns"
            " FROM exchanges GROUP BY session_id ORDER BY started DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in cur.fetchall()]

    def stats(self) -> dict:
        return {
            "facts": self.conn.execute("SELECT COUNT(*) FROM facts").fetchone()[0],
            "searches": self.conn.execute("SELECT COUNT(*) FROM searches").fetchone()[0],
            "sessions": self.conn.execute("SELECT COUNT(DISTINCT session_id) FROM exchanges").fetchone()[0],
            "exchanges": self.conn.execute("SELECT COUNT(*) FROM exchanges").fetchone()[0],
        }
