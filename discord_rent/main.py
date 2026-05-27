from __future__ import annotations

import logging
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from discord_rent.client import RentDiscordClient
from discord_rent.config import DB_PATH, load_settings, validate_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("discord_rent")


def main() -> None:
    settings = load_settings()
    err = validate_settings(settings)
    if err:
        logger.error("%s", err)
        sys.exit(1)
    if not DB_PATH.exists():
        logger.warning("БД пока нет (%s) — создастся при первом запуске FunPayRentBot", DB_PATH)

    client = RentDiscordClient(
        admin_ids=set(settings["admin_ids"]),
        guild_id=settings["guild_id"],
    )
    client.run(settings["token"])


if __name__ == "__main__":
    main()
