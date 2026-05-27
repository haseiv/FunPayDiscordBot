from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord import app_commands

from .account_line import parse_account_line
from .config import COOLDOWN_MINUTES, DATA_DIR, DB_PATH
from .db import Database

logger = logging.getLogger("discord_rent")

STATUS_EMOJI = {
    "available": "🟢",
    "rented": "🔴",
    "cooldown": "🟡",
    "maintenance": "⚪",
}


class RentDiscordClient(discord.Client):
    def __init__(self, admin_ids: set[int], guild_id: int | None) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.admin_ids = admin_ids
        self.guild_id = guild_id
        self.db = Database(DB_PATH)
        self.tree = app_commands.CommandTree(self)

    def _admin_only(self, user: discord.User | discord.Member) -> bool:
        return user.id in self.admin_ids

    async def setup_hook(self) -> None:
        self._register_commands()
        if self.guild_id:
            self.tree.copy_global_to(guild=discord.Object(id=self.guild_id))
            await self.tree.sync(guild=discord.Object(id=self.guild_id))
            logger.info("Slash-команды синхронизированы для guild %s", self.guild_id)
        else:
            await self.tree.sync()
            logger.info("Slash-команды синхронизированы глобально (до 1 часа)")

    def _register_commands(self) -> None:
        @self.tree.command(name="help", description="Список команд")
        async def cmd_help(interaction: discord.Interaction) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message(
                    f"Нет доступа. Ваш ID: `{interaction.user.id}` — добавьте в DISCORD_ADMIN_IDS.",
                    ephemeral=True,
                )
                return
            text = (
                "**FunPay Rent — Discord**\n\n"
                "`/status` — сводка\n"
                "`/accounts` — список аккаунтов\n"
                "`/account_add` — добавить строкой\n"
                "`/account_view` — карточка аккаунта\n"
                "`/account_delete` — удалить\n"
                "`/account_status` — сменить статус\n"
                "`/rentals` — активные аренды\n"
                "`/rental_end` — завершить аренду\n"
                "`/export` — скачать accounts.txt\n"
                "`/myid` — ваш Discord ID\n\n"
                "Формат: `product|login|password|email|note`"
            )
            await interaction.response.send_message(text, ephemeral=True)

        @self.tree.command(name="myid", description="Показать ваш Discord ID")
        async def cmd_myid(interaction: discord.Interaction) -> None:
            await interaction.response.send_message(
                f"Ваш ID: `{interaction.user.id}`", ephemeral=True
            )

        @self.tree.command(name="status", description="Статус бота и стока")
        async def cmd_status(interaction: discord.Interaction) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            s = self.db.stats()
            acc = s["accounts"]
            embed = discord.Embed(title="📊 Статус FunPay Rent", color=0x5865F2)
            embed.add_field(name="Аренды активные", value=str(s["active_rentals"]), inline=True)
            embed.add_field(name="Заказов всего", value=str(s["total_orders"]), inline=True)
            embed.add_field(
                name="Аккаунты",
                value=(
                    f"🟢 {acc.get('available', 0)} | 🔴 {acc.get('rented', 0)} | "
                    f"🟡 {acc.get('cooldown', 0)} | ⚪ {acc.get('maintenance', 0)}"
                ),
                inline=False,
            )
            embed.set_footer(text=f"БД: {DB_PATH}")
            await interaction.response.send_message(embed=embed, ephemeral=True)

        @self.tree.command(name="accounts", description="Список аккаунтов")
        @app_commands.describe(filter="available, rented, cooldown, maintenance или all")
        async def cmd_accounts(interaction: discord.Interaction, filter: str = "all") -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            status = None if filter == "all" else filter
            rows = self.db.list_accounts(status=status, limit=25)
            if not rows:
                await interaction.response.send_message("Список пуст.", ephemeral=True)
                return
            lines = []
            for r in rows:
                em = STATUS_EMOJI.get(r["status"], "•")
                lines.append(f"{em} `#{r['id']}` **{r['login']}** ({r['product_id']})")
            await interaction.response.send_message(
                "\n".join(lines)[:4000], ephemeral=True
            )

        @self.tree.command(name="account_add", description="Добавить аккаунт одной строкой")
        @app_commands.describe(line="product|login|password|email|note")
        async def cmd_account_add(interaction: discord.Interaction, line: str) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            parsed = parse_account_line(line)
            if not parsed:
                await interaction.response.send_message(
                    "Формат: `default|login|password|email|note`", ephemeral=True
                )
                return
            pid, login, pwd, email, note = parsed
            ok = self.db.add_account(pid, login, pwd, email, note)
            await interaction.response.send_message(
                "✅ Добавлено." if ok else "⚠️ Такой login уже есть.",
                ephemeral=True,
            )

        @self.tree.command(name="account_view", description="Просмотр аккаунта")
        async def cmd_account_view(interaction: discord.Interaction, account_id: int) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            a = self.db.get_account_by_id(account_id)
            if not a:
                await interaction.response.send_message("Не найден.", ephemeral=True)
                return
            em = STATUS_EMOJI.get(a["status"], "")
            embed = discord.Embed(
                title=f"{em} Аккаунт #{a['id']}",
                color=0x57F287 if a["status"] == "available" else 0xED4245,
            )
            embed.add_field(name="Product", value=a["product_id"], inline=True)
            embed.add_field(name="Статус", value=a["status"], inline=True)
            embed.add_field(name="Логин", value=f"`{a['login']}`", inline=False)
            embed.add_field(name="Пароль", value=f"||{a['password']}||", inline=False)
            embed.add_field(name="Email", value=a["email"] or "—", inline=True)
            embed.add_field(name="Заметка", value=a["note"] or "—", inline=True)
            await interaction.response.send_message(embed=embed, ephemeral=True)

        @self.tree.command(name="account_delete", description="Удалить аккаунт")
        async def cmd_account_delete(interaction: discord.Interaction, account_id: int) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            ok, msg = self.db.delete_account(account_id)
            await interaction.response.send_message(msg, ephemeral=True)

        @self.tree.command(name="account_status", description="Сменить статус аккаунта")
        @app_commands.describe(status="available, maintenance или cooldown")
        async def cmd_account_status(
            interaction: discord.Interaction, account_id: int, status: str
        ) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            ok, msg = self.db.set_account_status(account_id, status)
            await interaction.response.send_message(msg, ephemeral=True)

        @self.tree.command(name="rentals", description="Активные аренды")
        async def cmd_rentals(interaction: discord.Interaction) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            rows = self.db.get_active_rentals()
            if not rows:
                await interaction.response.send_message("Нет активных аренд.", ephemeral=True)
                return
            lines = []
            for r in rows[:20]:
                ends = datetime.fromisoformat(r["ends_at"])
                if ends.tzinfo is None:
                    ends = ends.replace(tzinfo=timezone.utc)
                lines.append(
                    f"**#{r['id']}** `{r['login']}` → {r['buyer_username']} "
                    f"до {ends.strftime('%d.%m %H:%M')} UTC | заказ `{r['order_id']}`"
                )
            await interaction.response.send_message(
                "\n".join(lines)[:4000], ephemeral=True
            )

        @self.tree.command(name="rental_end", description="Досрочно завершить аренду")
        async def cmd_rental_end(interaction: discord.Interaction, rental_id: int) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            ok = self.db.end_rental_by_id(rental_id, COOLDOWN_MINUTES)
            await interaction.response.send_message(
                "✅ Аренда завершена." if ok else "Не найдена.",
                ephemeral=True,
            )

        @self.tree.command(name="export", description="Экспорт accounts.txt")
        async def cmd_export(interaction: discord.Interaction) -> None:
            if not self._admin_only(interaction.user):
                await interaction.response.send_message("Нет доступа.", ephemeral=True)
                return
            await interaction.response.defer(ephemeral=True)
            path = DATA_DIR / "accounts_export.txt"
            n = self.db.export_accounts_to_file(path)
            await interaction.followup.send(
                f"Экспорт: **{n}** аккаунтов",
                file=discord.File(path, filename="accounts.txt"),
                ephemeral=True,
            )

    async def on_ready(self) -> None:
        logger.info("Discord: %s (id=%s)", self.user, self.user.id if self.user else "?")
        if self.guild_id:
            ch_id = None  # optional notify on ready
            pass
