import asyncio
import logging
import os
import sys
from pathlib import Path

import asyncpg
import colorlog
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from bot.engine.cooldown_manager import CooldownManager
from bot.engine.lang_utils import LanguageManager

load_dotenv()
#----------------------------------------------------------------
#LOGGING SETUP
#----------------------------------------------------------------

def setup_logging() -> None: 
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        "%(log_color)s%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(level=level, handlers=[handler])

log = logging.getLogger("mime_bot")
#----------------------------------------------------------------
#BOT CLASS
#----------------------------------------------------------------
class MimeBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True #required to react to messages
        intents.members = True #required to get new members info

        super().__init__(
            command_prefix="!", #not used but required by commands.Bot
            intents = intents,
            help_command=None, #disabling default help command
        )
        self.db_pool: asyncpg.Pool | None = None

        self.lang = LanguageManager(default_language="en")
        self.cooldown = CooldownManager()

    async def setup_hook(self) -> None: #Setup hook is  called by discord.py when the bot is ready, but we will do it there , before it gets collecting events
        self.lang.load_from_directory(Path("bot/data/lang"))
        await self._connect_database()
        await self._load_extension()

    async def _connect_database(self) -> None:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            log.critical("DATABASE_URL not set in environment variables, stopping bot from starting")
            sys.exit(1)

        try:
            self.db_pool = await asyncpg.create_pool(
                database_url,
                min_size = 2, #min connections to database
                max_size = 10, #max connections to database
            )
            log.info("Succesfully connected to database and initialized pool")
        except Exception as e:
            log.critical(f"Cannot connect to database: {e}")
            sys.exit(1)
    
    async def _load_extension(self) -> None:
        modules_path = Path("bot/modules")
        loaded, failed = 0,0

        for file in sorted(modules_path.rglob("*.py")):
            #ignoring files starting from "_" (ex. __init__.py) as they are just helper files and not actual cogs
            if file.name.startswith("_"):
                continue

            #changing file path to python module notation path(ex. bot/modules/fun.py -> bot.modules.fun)
            module_name = str(file.with_suffix("")).replace("/", ".")

            try:
                await self.load_extension(module_name)
                log.debug(f"Loaded extension {module_name}")
                loaded += 1
            except Exception as e:
                log.error(f"Failed to load extension {module_name}: {e}")
                failed += 1

        log.info(f"Finished loading extensions. Successfully loaded: {loaded}, Failed to load: {failed}")
    
    async def on_ready(self) -> None:
        log.info(f"Bot is ready, logged in as {self.user} (ID: {self.user.id})")
        log.info(f"Connected to {len(self.guilds)} guilds")
        log.info("If needed, use /sync to sync commands with Discord")

    async def close(self) -> None:
        if self.db_pool:
            await self.db_pool.close()
            log.info("Database pool closed")
        await super().close()
#----------------------------------------------------------------
#SLASH COMMANDS GLOBAL ERROR HANDLER
#----------------------------------------------------------------
async def on_app_command_error(
    interaction: discord.Interaction, 
    error: app_commands.AppCommandError,
) -> None:
    command_name = interaction.command.name if interaction.command else "unknown"
    log.error(f"Error in command '{command_name}': {error}")

    message = "An error occurred."

    bot = interaction.client
    if isinstance(bot, MimeBot):
        message = await bot.lang.get(
            key="global.errors.generic",
            db_pool=bot.db_pool,
            guild_id=interaction.guild_id,
            user_id=interaction.user.id if interaction.user else None,
            is_dm = interaction.guild is None,
        )

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)
#----------------------------------------------------------------
#ENTRY POINT
#----------------------------------------------------------------
async def main() -> None:
    setup_logging()

    token = os.getenv("DISCORD_TOKEN")
    if not token:
        log.critical("DISCORD_TOKEN not set in environment variables, stopping bot from starting")
        sys.exit(1)
    
    bot = MimeBot()
    bot.tree.on_error = on_app_command_error

    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
    