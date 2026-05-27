from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


def _admin_ids() -> set[int]:
    raw = os.getenv("DISCORD_ADMIN_IDS", "").strip()
    if not raw:
        return set()
    return {int(x.strip()) for x in raw.replace(";", ",").split(",") if x.strip().isdigit()}


DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GUILD_ID = os.getenv("DISCORD_GUILD_ID", "").strip()
ADMIN_IDS = _admin_ids()
DB_PATH = Path(os.getenv("FUNPAY_DB_PATH", str(BASE_DIR.parent / "FunPayRentBot" / "data" / "rentals.db")))
NOTIFY_CHANNEL_ID = os.getenv("DISCORD_NOTIFY_CHANNEL_ID", "").strip()


def is_admin(user_id: int) -> bool:
    if not ADMIN_IDS:
        return True
    return user_id in ADMIN_IDS
