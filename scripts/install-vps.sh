#!/bin/bash
# Установка Discord-бота на Ubuntu VPS (рядом с FunPayRentBot)
set -euo pipefail

INSTALL_DIR="${1:-/opt/FunPayDiscordBot}"
FUNPAY_DATA="${2:-/opt/FunPayRentBot/data}"

echo "=== FunPayDiscordBot на VPS ==="
apt-get update -qq
apt-get install -y -qq git docker.io docker-compose-v2 2>/dev/null || true
systemctl enable docker --now 2>/dev/null || true

if [ ! -d "$INSTALL_DIR" ]; then
  echo "Скопируйте папку FunPayDiscordBot в $INSTALL_DIR (git clone или scp)"
  exit 1
fi

cd "$INSTALL_DIR"
chmod +x scripts/*.sh 2>/dev/null || true

if [ ! -f .env ]; then
  cp .env.example .env
  echo ">>> nano $INSTALL_DIR/.env"
  exit 0
fi

mkdir -p "$FUNPAY_DATA"
export DB_PATH="$FUNPAY_DATA/rentals.db"

if ! grep -qE '^DISCORD_BOT_TOKEN=.{20,}' .env; then
  echo "Заполните .env (DISCORD_BOT_TOKEN, DISCORD_ADMIN_IDS, DISCORD_GUILD_ID)"
  exit 0
fi

# docker-compose монтирует ../FunPayRentBot/data — правим путь если FunPay в /opt
cat > docker-compose.override.yml <<EOF
services:
  discord-bot:
    volumes:
      - ${FUNPAY_DATA}:/data
    environment:
      DB_PATH: /data/rentals.db
EOF

docker compose -f docker-compose.yml -f docker-compose.override.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.override.yml ps
echo "Готово. В Discord на сервере: /help"
