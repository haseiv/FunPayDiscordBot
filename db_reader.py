from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class RentDb:
    def __init__(self, path: Path) -> None:
        self.path = path

    def available(self) -> bool:
        return self.path.is_file()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def account_counts(self) -> dict[str, int]:
        if not self.available():
            return {}
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) c FROM accounts GROUP BY status"
            ).fetchall()
        return {r["status"]: r["c"] for r in rows}

    def active_rentals(self, limit: int = 15) -> list[dict[str, Any]]:
        if not self.available():
            return []
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT r.order_id, r.buyer_username, r.ends_at, r.hours,
                       a.login, a.product_id
                FROM rentals r
                JOIN accounts a ON a.id = r.account_id
                WHERE r.status = 'active'
                ORDER BY r.ends_at
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        if not self.available():
            return {"db": False}
        with self._connect() as conn:
            active = conn.execute(
                "SELECT COUNT(*) c FROM rentals WHERE status='active'"
            ).fetchone()["c"]
            total = conn.execute(
                "SELECT COUNT(DISTINCT order_id) c FROM rentals"
            ).fetchone()["c"]
        return {"db": True, "active_rentals": active, "total_orders": total, "accounts": self.account_counts()}
