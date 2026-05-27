# FunPayDiscordBot

Отдельный **Discord-бот** для панели аренды. Работает с **той же базой**, что FunPayRentBot (аккаунты и аренды общие).

Папка: `Документы\FunPayDiscordBot`  
FunPay (автовыдача): `Документы\FunPayRentBot`

---

## 1. Создать бота в Discord

1. [discord.com/developers/applications](https://discord.com/developers/applications) → **New Application**
2. **Bot** → **Reset Token** → скопировать токен
3. Включить **MESSAGE CONTENT INTENT** (Privileged Gateway Intents)
4. **OAuth2 → URL Generator** → scopes: `bot`, `applications.commands` → пригласить на сервер

---

## 2. Ваш Discord ID

Настройки Discord → Расширенные → **Режим разработчика** → ПКМ по себе → **Копировать ID**

ID сервера: ПКМ по иконке сервера → **Копировать ID**

---

## 3. Настройка

```powershell
cd "C:\Users\rahsa\OneDrive\Документы\FunPayDiscordBot"
copy .env.example .env
notepad .env
```

```env
DISCORD_BOT_TOKEN=...
DISCORD_ADMIN_IDS=ваш_id
DISCORD_GUILD_ID=id_сервера
```

---

## 4. Запуск

```powershell
.\scripts\start.ps1
```

Или на VPS рядом с FunPayRentBot:

```bash
cd /opt/FunPayDiscordBot
docker compose up -d --build
```

---

## Команды (slash `/`)

| Команда | Описание |
|---------|----------|
| `/help` | справка |
| `/myid` | ваш ID |
| `/status` | сток и аренды |
| `/accounts` | список |
| `/account_add` | `default\|login\|pass\|email\|note` |
| `/account_view` | карточка с паролем |
| `/account_delete` | удалить |
| `/account_status` | available / maintenance / cooldown |
| `/rentals` | активные аренды |
| `/rental_end` | завершить аренду |
| `/export` | файл accounts.txt |

Ответы **только вам** (ephemeral), кроме случаев с файлом.

---

## Два бота вместе

| Бот | Задача |
|-----|--------|
| **FunPayRentBot** (VPS Docker) | FunPay: заказы, выдача, Telegram |
| **FunPayDiscordBot** | Discord: аккаунты, статус, аренды |

Оба читают `FunPayRentBot/data/rentals.db`.
