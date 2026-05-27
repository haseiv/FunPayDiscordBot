# Discord-бот на VPS

FunPayRentBot и FunPayDiscordBot на **одном сервере**, одна база `rentals.db`.

---

## Вариант A — WinSCP (без GitHub)

1. Установите [WinSCP](https://winscp.net/)
2. Подключитесь: IP, `root`, пароль
3. Перетащите папку с ПК  
   `C:\Users\rahsa\OneDrive\Документы\FunPayDiscordBot`  
   → на сервер в `/opt/FunPayDiscordBot`

SSH:

```bash
cd /opt/FunPayDiscordBot
cp .env.example .env
nano .env
```

Запуск:

```bash
docker compose -f docker-compose.yml up -d --build
```

Если FunPayRentBot в `/opt/FunPayRentBot`:

```bash
nano docker-compose.yml
```

В `volumes` укажите:

```yaml
volumes:
  - /opt/FunPayRentBot/data:/data
environment:
  DB_PATH: /data/rentals.db
```

```bash
docker compose up -d --build
docker compose logs -f
```

---

## Вариант B — GitHub

1. Создайте репозиторий `FunPayDiscordBot`, залейте код с ПК
2. На VPS:

```bash
git clone https://github.com/ВАШ_ЛОГИН/FunPayDiscordBot.git /opt/FunPayDiscordBot
cd /opt/FunPayDiscordBot
cp .env.example .env
nano .env
```

Правка `docker-compose.yml` (путь к данным FunPay) и:

```bash
docker compose up -d --build
```

---

## .env на сервере

```env
DISCORD_BOT_TOKEN=...
DISCORD_ADMIN_IDS=ваш_discord_id
DISCORD_GUILD_ID=id_вашего_сервера
```

`DISCORD_GUILD_ID` — команды `/` появятся сразу (не ждать час).

---

## Проверка

```bash
docker compose logs -f
```

В Discord на вашем сервере: `/help`, `/status`

---

## Два контейнера на одном VPS

```bash
cd /opt/FunPayRentBot && docker compose up -d    # FunPay + Telegram
cd /opt/FunPayDiscordBot && docker compose up -d  # Discord
```

---

## Команды

```bash
docker compose restart
docker compose logs -f
docker compose down
```
