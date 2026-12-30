
from app.core.config import get_settings
from app.db.session import db

async def run_migrations() -> None:
    async with db.get_pool().acquire() as conn:
        await conn.execute(
            "SELECT pg_advisory_lock($1::bigint)",
            get_settings().LOCK_ID
        )

        try:
            await conn.execute(
                """
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        version TEXT PRIMARY KEY,
                        applied_at TIMESTAMPZ NOT NULL DEFAULT NOE()
                    )
                """
            )

            rows = await conn.fetch("SELECT version FROM schema_migrations")
            applied = {row["version"] for row in rows}

            for file in sorted(get_settings().MIGRATIONS_DIR.glob("*.sql")):
                if file.name in applied:
                    continue

                async with conn.transaction():
                    sql = file.read_text(encoding="utf-8")
                    await conn.execute(sql)
                    await conn.execute(
                        """
                            INSERT INTO schema_migrations (version)
                            VALUES ($1)
                        """,
                        file.name
                    )

        finally:
            await conn.execute(
                "SELECT pg_advisory_unlock($1::bigint)",
                get_settings().LOCK_ID
            )

