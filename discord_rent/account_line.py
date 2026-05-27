from __future__ import annotations


def parse_account_line(text: str) -> tuple[str, str, str, str, str] | None:
    line = text.strip()
    if not line or line.startswith("#"):
        return None
    parts = [p.strip() for p in line.split("|")]
    if len(parts) < 3:
        return None
    product_id = parts[0] or "default"
    login, password = parts[1], parts[2]
    email = parts[3] if len(parts) > 3 else ""
    note = parts[4] if len(parts) > 4 else ""
    return product_id, login, password, email, note
