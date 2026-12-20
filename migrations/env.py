"""Use only the explicitly configured PostgreSQL connection for migrations."""

import asyncio
import os

from alembic import context
from sqlalchemy import Connection, make_url, pool
from sqlalchemy.ext.asyncio import create_async_engine

from dharana.db.models import Base

url = make_url(os.environ["DHARANA_POSTGRES_URL"])
if url.get_backend_name() != "postgresql":
    raise ValueError("Migrations require PostgreSQL")
url = url.set(drivername="postgresql+asyncpg")


def migrate(connection: Connection | None = None) -> None:
    context.configure(connection=connection, url=url, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    engine = create_async_engine(url, poolclass=pool.NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    migrate()
else:
    asyncio.run(online())
