"""Memory - command history in the local SQLite database dvsynq.db.

Every command DVSynq runs or sends on your behalf is recorded with where it ran and how it ended:
command bar / MultiExec sends, AI agent commands, Kube and Pulse probes, Transfer operations and CLI runs.
Searchable from the Memory panel, the AI agent (command_history tool) and `dvsynq history`.
Local only; passwords never reach it (commands are stored as typed, prompts are not)."""
from __future__ import annotations

import os
import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  source TEXT NOT NULL,          -- cmdbar | agent | kube | pulse | transfer | cli | terminal
  session TEXT DEFAULT '',       -- session / tab title
  host TEXT DEFAULT '',
  command TEXT NOT NULL,
  exit_code INTEGER,
  seconds REAL
);
CREATE INDEX IF NOT EXISTS history_ts ON history(ts);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""
MAX_ROWS = 200_000


class History:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self.damaged = ""
        try:
            self._open()
            if self.db.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("the quick check found an error")
        except sqlite3.OperationalError:            # held by another program, or the folder cannot be written: not damaged
            raise
        except sqlite3.DatabaseError as e:          # a history must not keep the program from starting
            self.db.close()
            bad = self.path.with_name(f"{self.path.stem}.corrupt-{int(time.time())}{self.path.suffix}")
            os.replace(self.path, bad)
            for end in ("-wal", "-shm"):
                self.path.with_name(self.path.name + end).unlink(missing_ok=True)
            self.damaged = f"The command history was damaged ({e}). It starts empty. The damaged file was kept: {bad.name}"
            self._open()
        self.db.execute("INSERT OR IGNORE INTO meta VALUES ('created', ?)", (time.strftime("%Y-%m-%d %H:%M:%S"),))
        self.db.commit()

    def _open(self) -> None:
        self.db = sqlite3.connect(str(self.path), check_same_thread=False, timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)

    def add(self, command: str, source: str, session: str = "", host: str = "", exit_code: int | None = None,
            seconds: float | None = None) -> int:
        command = (command or "").strip()
        if not command:
            return 0
        with self._lock:
            cur = self.db.execute("INSERT INTO history(ts, source, session, host, command, exit_code, seconds) VALUES (?,?,?,?,?,?,?)",
                                  (time.time(), source, session or "", host or "", command[:8000], exit_code, seconds))
            if cur.lastrowid % 1000 == 0:
                self.db.execute("DELETE FROM history WHERE id <= ?", (cur.lastrowid - MAX_ROWS,))
            self.db.commit()
            return int(cur.lastrowid)

    def search(self, q: str = "", source: str = "", session: str = "", limit: int = 200, unique: bool = False) -> list[dict]:
        where, args = [], []
        for term in (q or "").split():
            where.append("(command LIKE ? ESCAPE '\\' OR session LIKE ? ESCAPE '\\' OR host LIKE ? ESCAPE '\\')")
            like = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            args += [like, like, like]
        if source:
            where.append("source = ?")
            args.append(source)
        if session:
            where.append("session = ?")
            args.append(session)
        sql = "SELECT id, ts, source, session, host, command, exit_code, seconds FROM history"
        if where:
            sql += " WHERE " + " AND ".join(where)
        if unique:
            sql = f"SELECT * FROM ({sql}) GROUP BY command HAVING id = MAX(id)"
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(max(1, min(int(limit or 200), 5000)))
        with self._lock:
            rows = self.db.execute(sql, args).fetchall()
        keys = ("id", "ts", "source", "session", "host", "command", "exit_code", "seconds")
        return [dict(zip(keys, r)) for r in rows]

    def stats(self) -> dict:
        with self._lock:
            n = self.db.execute("SELECT COUNT(*) FROM history").fetchone()[0]
            by = dict(self.db.execute("SELECT source, COUNT(*) FROM history GROUP BY source").fetchall())
        return {"count": n, "by_source": by, "path": str(self.path)}

    def clear(self) -> None:
        with self._lock:
            self.db.execute("DELETE FROM history")
            self.db.commit()

    def close(self) -> None:
        with self._lock:
            self.db.close()
