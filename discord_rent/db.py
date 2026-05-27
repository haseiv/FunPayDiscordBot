from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT NOT NULL,
    login TEXT NOT NULL,
    password TEXT NOT NULL,
    email TEXT DEFAULT '',
    note TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'available',
    cooldown_until TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(product_id, login)
);

CREATE TABLE IF NOT EXISTS rentals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL UNIQUE,
    account_id INTEGER NOT NULL,
    buyer_username TEXT NOT NULL,
    buyer_id INTEGER,
    product_id TEXT NOT NULL,
    hours REAL NOT NULL,
    started_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    reminded_flags TEXT DEFAULT '',
    chat_id TEXT,
    FOREIGN KEY(account_id) REFERENCES accounts(id)
);

CREATE INDEX IF NOT EXISTS idx_rentals_status_ends ON rentals(status, ends_at);
CREATE INDEX IF NOT EXISTS idx_accounts_product_status ON accounts(product_id, status);
"""


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._init()

    def _init(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def import_accounts_file(self, file_path: Path) -> int:
        if not file_path.exists():
            return 0
        added = 0
        now = _utc_now_iso()
        with self.connect() as conn:
            for line in file_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [p.strip() for p in line.split("|")]
                if len(parts) < 3:
                    continue
                product_id, login, password = parts[0], parts[1], parts[2]
                email = parts[3] if len(parts) > 3 else ""
                note = parts[4] if len(parts) > 4 else ""
                try:
                    conn.execute(
                        """
                        INSERT INTO accounts (product_id, login, password, email, note, status, created_at)
                        VALUES (?, ?, ?, ?, ?, 'available', ?)
                        """,
                        (product_id, login, password, email, note, now),
                    )
                    added += 1
                except sqlite3.IntegrityError:
                    pass
        return added

    def count_accounts(self, product_id: str | None = None) -> dict[str, int]:
        with self.connect() as conn:
            if product_id:
                rows = conn.execute(
                    "SELECT status, COUNT(*) c FROM accounts WHERE product_id=? GROUP BY status",
                    (product_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT status, COUNT(*) c FROM accounts GROUP BY status"
                ).fetchall()
        return {r["status"]: r["c"] for r in rows}

    def get_active_rentals(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT r.*, a.login, a.password, a.email
                FROM rentals r
                JOIN accounts a ON a.id = r.account_id
                WHERE r.status='active'
                ORDER BY r.ends_at
                """
            ).fetchall()

    def end_rental(self, rental_id: int, cooldown_minutes: int) -> None:
        from datetime import timedelta

        now = datetime.now(timezone.utc)
        cooldown_until = (now + timedelta(minutes=cooldown_minutes)).isoformat()
        with self.connect() as conn:
            row = conn.execute("SELECT account_id FROM rentals WHERE id=?", (rental_id,)).fetchone()
            if not row:
                return
            conn.execute("UPDATE rentals SET status='ended' WHERE id=?", (rental_id,))
            status = "cooldown" if cooldown_minutes > 0 else "available"
            conn.execute(
                "UPDATE accounts SET status=?, cooldown_until=? WHERE id=?",
                (status, cooldown_until if cooldown_minutes > 0 else None, row["account_id"]),
            )

    def end_rental_by_id(self, rental_id: int, cooldown_minutes: int) -> bool:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id FROM rentals WHERE id=? AND status='active'", (rental_id,)
            ).fetchone()
        if not row:
            return False
        self.end_rental(rental_id, cooldown_minutes)
        return True

    def add_account(
        self,
        product_id: str,
        login: str,
        password: str,
        email: str = "",
        note: str = "",
    ) -> bool:
        now = _utc_now_iso()
        with self.connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO accounts (product_id, login, password, email, note, status, created_at)
                    VALUES (?, ?, ?, ?, ?, 'available', ?)
                    """,
                    (product_id, login, password, email, note, now),
                )
                return True
            except sqlite3.IntegrityError:
                return False

    def list_accounts(
        self,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[sqlite3.Row]:
        with self.connect() as conn:
            if status:
                return conn.execute(
                    """
                    SELECT id, product_id, login, status, email, note
                    FROM accounts WHERE status=? ORDER BY id LIMIT ? OFFSET ?
                    """,
                    (status, limit, offset),
                ).fetchall()
            return conn.execute(
                """
                SELECT id, product_id, login, status, email, note
                FROM accounts ORDER BY id LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

    def get_account_by_id(self, account_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()

    def delete_account(self, account_id: int) -> tuple[bool, str]:
        with self.connect() as conn:
            row = conn.execute("SELECT status, login FROM accounts WHERE id=?", (account_id,)).fetchone()
            if not row:
                return False, "Аккаунт не найден"
            if row["status"] == "rented":
                return False, "Нельзя удалить: аккаунт в аренде"
            conn.execute("DELETE FROM accounts WHERE id=?", (account_id,))
        return True, f"Удалён {row['login']}"

    def set_account_status(self, account_id: int, status: str) -> tuple[bool, str]:
        allowed = {"available", "maintenance", "cooldown"}
        if status not in allowed:
            return False, "Недопустимый статус"
        with self.connect() as conn:
            row = conn.execute("SELECT status, login FROM accounts WHERE id=?", (account_id,)).fetchone()
            if not row:
                return False, "Не найден"
            if row["status"] == "rented":
                return False, "Аккаунт сейчас в аренде"
            conn.execute(
                "UPDATE accounts SET status=?, cooldown_until=NULL WHERE id=?",
                (status, account_id),
            )
        return True, f"{row['login']} → {status}"

    def update_account_password(self, account_id: int, password: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("UPDATE accounts SET password=? WHERE id=?", (password, account_id))
            return cur.rowcount > 0

    def export_accounts_to_file(self, file_path: Path) -> int:
        lines = ["# product_id|login|password|email|note"]
        for r in self.list_accounts(limit=10_000):
            full = self.get_account_by_id(int(r["id"]))
            if not full:
                continue
            lines.append(
                f"{full['product_id']}|{full['login']}|{full['password']}|{full['email'] or ''}|{full['note'] or ''}"
            )
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return len(lines) - 1

    def get_rental_by_id(self, rental_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT r.*, a.login, a.password, a.email
                FROM rentals r JOIN accounts a ON a.id = r.account_id
                WHERE r.id = ?
                """,
                (rental_id,),
            ).fetchone()

    def stats(self) -> dict[str, Any]:
        with self.connect() as conn:
            active = conn.execute(
                "SELECT COUNT(*) c FROM rentals WHERE status='active'"
            ).fetchone()["c"]
            ended = conn.execute(
                "SELECT COUNT(*) c FROM rentals WHERE status='ended'"
            ).fetchone()["c"]
            revenue = conn.execute(
                "SELECT COUNT(DISTINCT order_id) c FROM rentals"
            ).fetchone()["c"]
        acc = self.count_accounts()
        return {"active_rentals": active, "ended_rentals": ended, "total_orders": revenue, "accounts": acc}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
