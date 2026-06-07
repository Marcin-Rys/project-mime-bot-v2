import logging
import discord
from discord.ext import commands

log = logging.getLogger("mime_bot.auto_responder")

class AutoResponder(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
    
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if not message.guild:
            return
        if not self.bot.db_pool:
            return

        can_use, reason = await self.bot.cooldown.check_and_record(
        db_pool=self.bot.db_pool,
        user_id=message.author.id,
        guild_id=message.guild.id,
        module_name="auto_responder",
        )
        if not can_use:
            try:
                await message.delete()
            except discord.Forbidden:
                pass
            try:
                await message.author.send(reason)
            except discord.Forbidden:
                await message.reply(reason, mention_author=False)
            return
        
        content = message.content.strip()
        if not content:
            return
        
        query = """
            SELECT response
            FROM module_auto_responder
            WHERE guild_id = $1
                AND is_active = TRUE
                AND LOWER(trigger) = LOWER($2)
            ORDER BY RANDOM()
            LIMIT 1
        """

        try:
            async with self.bot.db_pool.acquire() as conn:
                row = await conn.fetchrow(query, message.guild.id, content)
        except Exception as e:
            log.error("DB error in module_auto_responder: %s", e)
            return

        if row:
            await message.channel.send(row["response"])

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoResponder(bot))
