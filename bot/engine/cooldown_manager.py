import asyncpg
import logging

log = logging.getLogger("mime_bot.cooldown_manager")


class CooldownManager:
    def __init__(self, default_cooldown_message: str = "Slow down a bit!") -> None:
        self.default_cooldown_message = default_cooldown_message

    async def check_and_record(
        self,
        db_pool: asyncpg.Pool,
        user_id: int,
        guild_id: int,
        module_name: str,
    ) -> tuple[bool, str]:
        rule = await self._get_rule(db_pool, guild_id, module_name)
        if not rule:
            return True, ""

        usage_count = await self._get_usage_count(
            db_pool=db_pool,
            user_id=user_id,
            guild_id=guild_id,
            module_name=module_name,
            period_seconds=rule["period_seconds"],
        )

        if usage_count < rule["limit_count"]:
            await self.record_usage(db_pool, user_id, guild_id, module_name)
            return True, ""

        message = rule["cooldown_message"] or self.default_cooldown_message
        return False, message

    async def record_usage(
        self,
        db_pool: asyncpg.Pool,
        user_id: int,
        guild_id: int,
        module_name: str,
    ) -> None:
        query = """
            INSERT INTO cooldown_usage (user_id, guild_id, module_name)
            VALUES ($1, $2, $3)
        """
        async with db_pool.acquire() as conn:
            await conn.execute(query, user_id, guild_id, module_name)

    async def _get_rule(
        self,
        db_pool: asyncpg.Pool,
        guild_id: int,
        module_name: str,
    ) -> asyncpg.Record | None:
        query = """
            SELECT limit_count, period_seconds, cooldown_message
            FROM  cooldown_rules
            WHERE guild_id = $1
                AND module_name = $2
            LIMIT 1
        """
        async with db_pool.acquire() as conn:
            return await conn.fetchrow(query, guild_id, module_name)

    async def _get_usage_count(
        self,
        db_pool: asyncpg.Pool,
        user_id: int,
        guild_id: int,
        module_name: str,
        period_seconds: int,
    ) -> int:
        query = """
            SELECT COUNT(*)::INT
            FROM cooldown_usage
            WHERE user_id = $1
                AND guild_id = $2
                AND module_name = $3
                AND used_at >= NOW() - ($4 * INTERVAL '1 second')
        """
        async with db_pool.acquire() as conn:
            return await conn.fetchval(query, user_id, guild_id, module_name, period_seconds)

