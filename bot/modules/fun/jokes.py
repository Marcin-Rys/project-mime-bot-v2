import logging
import discord
from discord import app_commands
from discord.ext import commands

log = logging.getLogger("mime_bot.jokes")

class Jokes(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="joke", description="Get a joke!")
    @app_commands.describe(
        category="Optional category of the joke",
        global_pool="0 = Guild and global approved jokes(default), 1 = global only, 2 = guild only (not available in DMs)"
    )
    @app_commands.choices(
        global_pool=[
            app_commands.Choice(name="Guild and global approved jokes (0)", value=0),
            app_commands.Choice(name="Global only jokes (1)", value=1),
            app_commands.Choice(name="Guild only jokes (2)", value=2)
        ]
    )
        
    async def joke(
        self,
        interaction: discord.Interaction,
        global_pool: app_commands.Choice[int] | None = None,
        category: str | None = None,
    ) -> None:
        is_dm = interaction.guild is None
        ### Translation helper function
        async def tr(key: str) -> str:
            return await self.bot.lang.get(
                key=key,
                db_pool=self.bot.db_pool,
                guild_id=interaction.guild_id,
                user_id=interaction.user.id,
                is_dm=is_dm,
            )
        msg_db_unavailable = await tr("jokes.errors.db_unavailable")
        msg_db_error = await tr("jokes.errors.db")
        msg_dm_guild_only = await tr("jokes.errors.dm_guild_only")
        msg_cooldown = await tr("jokes.errors.cooldown")
        msg_no_result = await tr("jokes.errors.no_results")
        
        if not getattr(self.bot, "db_pool", None):
            await interaction.response.send_message(
                msg_db_unavailable,
                ephemeral=True,
            )
            return

        mode = 0 if global_pool is None else global_pool.value #default: guild + global approved
        
        if is_dm:
            if mode == 2:
                await interaction.response.send_message(
                    msg_dm_guild_only,
                    ephemeral=True,
                )
                return
            mode = 1  # Force global only in DMs

        if not is_dm: #Cooldown only in guilds, not in DMs
            can_use, reason = await self.bot.cooldown.check_and_record(
                db_pool=self.bot.db_pool,
                user_id=interaction.user.id,
                guild_id=interaction.guild_id,
                module_name="jokes",
            )
            if not can_use:
                await interaction.response.send_message(
                    reason or msg_cooldown, ephemeral=True
                )
                return

        # mode == 1 -> global only
        if mode == 1:
            if category:
                query = """
                    SELECT content, category
                    FROM jokes
                    WHERE scope = 'global'
                      AND visibility_status = 'global_approved'
                      AND is_active = TRUE
                      AND LOWER(category) = LOWER($1)
                    ORDER BY RANDOM()
                    LIMIT 1
                """
                params = (category,)
            else:
                query = """
                    SELECT content, category
                    FROM jokes
                    WHERE scope = 'global'
                      AND visibility_status = 'global_approved'
                      AND is_active = TRUE
                    ORDER BY RANDOM()
                    LIMIT 1
                """
                params = ()

        elif mode == 2: #guild only jokes
            if category:
                query = """
                    SELECT content, category
                    FROM jokes
                    WHERE scope = 'guild'
                      AND guild_id = $1
                      AND is_active = TRUE
                      AND LOWER(category) = LOWER($2)
                    ORDER BY RANDOM()
                    LIMIT 1
                """
                params = (interaction.guild_id, category)
            else:
                query = """
                    SELECT content, category
                    FROM jokes
                    WHERE scope = 'guild'
                      AND guild_id = $1
                      AND is_active = TRUE
                    ORDER BY RANDOM()
                    LIMIT 1
                """
                params = (interaction.guild_id,)

        else:
            if category:
                query = """
                    SELECT content, category
                    FROM (
                        SELECT content, category
                        FROM jokes
                        WHERE scope = 'guild'
                          AND guild_id = $1
                          AND is_active = TRUE
                          AND LOWER(category) = LOWER($2)

                        UNION ALL

                        SELECT content, category
                        FROM jokes
                        WHERE scope = 'global'
                          AND visibility_status = 'global_approved'
                          AND is_active = TRUE
                          AND LOWER(category) = LOWER($2)
                    ) AS pool
                    ORDER BY RANDOM()
                    LIMIT 1
                """
                params = (interaction.guild_id, category)
            else:
                query = """
                    SELECT content, category
                    FROM (
                        SELECT content, category
                        FROM jokes
                        WHERE scope = 'guild'
                          AND guild_id = $1
                          AND is_active = TRUE

                        UNION ALL

                        SELECT content, category
                        FROM jokes
                        WHERE scope = 'global'
                          AND visibility_status = 'global_approved'
                          AND is_active = TRUE
                    ) AS pool
                    ORDER BY RANDOM()
                    LIMIT 1
                """
                params = (interaction.guild_id,)

        try:
            async with self.bot.db_pool.acquire() as conn:
                row = await conn.fetchrow(query, *params)
        except Exception as exc:
            log.error("DB error in /joke command: %s", exc)
            await interaction.response.send_message(
                msg_db_error,
                ephemeral=True,
            )
            return

        if not row:
            await interaction.response.send_message(
                msg_no_result,
                ephemeral=True,
            )
            return

        safe_content = discord.utils.escape_mentions(row["content"])
        await interaction.response.send_message(safe_content)

    async def cog_load(self) -> None:
        # Optional static localization for command name/description.
        # Recommended safe variant:
        self.joke.name_localizations = {
            discord.Locale.polish: "zart",
        }
        self.joke.description_localizations = {
            discord.Locale.polish: "Wylosuj dowcip",
        }

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Jokes(bot))