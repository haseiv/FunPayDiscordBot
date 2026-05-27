from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Общая база с FunPayRentBot (одни аккаунты и аренды)
_default_db = PROJECT_ROOT.parent / "FunPayRentBot" / "data" / "rentals.db"
DB_PATH = Path(os.environ.get("DB_PATH", str(_default_db)))
DATA_DIR = DB_PATH.parent

COOLDOWN_MINUTES = int(os.environ.get("COOLDOWN_MINUTES", "30"))


def load_settings() -> dict:
    token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    admins_raw = os.environ.get("DISCORD_ADMIN_IDS", "").strip()
    admin_ids = [
        int(x.strip())
        for x in admins_raw.replace(";", ",").split(",")
        if x.strip().isdigit()
    ]
    guild_id = os.environ.get("DISCORD_GUILD_ID", "").strip()
    guild = int(guild_id) if guild_id.isdigit() else None
    notify_channel = os.environ.get("DISCORD_NOTIFY_CHANNEL_ID", "").strip()
    channel_id = int(notify_channel) if notify_channel.isdigit() else None
    return {
        "token": token,
        "admin_ids": admin_ids,
        "guild_id": guild,
        "notify_channel_id": channel_id,
    }


def validate_settings(s: dict) -> str | None:
    if not s["token"]:
        return "DISCORD_BOT_TOKEN не задан"
    if not s["admin_ids"]:
        return "DISCORD_ADMIN_IDS не задан (ваш Discord User ID)"
    return None
