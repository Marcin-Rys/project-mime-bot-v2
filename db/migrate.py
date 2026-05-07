import os
import pathlib
import asyncpg

MIGRATIONS_DIR = pathlib.Path(__file__).parent / "migrations"

async def main() -> None:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required")

    pool = await asyncpg.create_pool(database_url)
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        applied = await conn.fetch("""
            SELECT version
            FROM schema_migrations
            ORDER BY version
        """)

        applied_versions = {row["version"] for row in applied}

        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = path.stem
            if version in applied_versions:
                continue

            sql = path.read_text(encoding="utf-8")
            await conn.execute(sql)
            await conn.execute(
                "INSERT INTO schema_migrations (version) VALUES ($1)",
                version,
            )
            print(f"Applied migration: {version}")

    await pool.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())