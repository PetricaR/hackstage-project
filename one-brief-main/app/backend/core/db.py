import logging
from collections.abc import AsyncGenerator

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from core.config import settings

logger = logging.getLogger(__name__)

engine = create_async_engine(settings.database_url, echo=False, future=True)

async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# Columns added to a model after the app has been run somewhere. `create_all` creates
# tables and then leaves them alone, so on an existing database a new column is simply
# absent and every query against that table fails — which is a broken app on the next
# `git pull`, not a migration someone chose to skip. Until there is a real migration tool
# here, additive columns are declared below and added on startup if missing.
#
# Strictly additive, and only for columns whose default is empty. Anything that has to move
# or reshape existing data belongs in a migration, not here.
_ADDED_COLUMNS: dict[tuple[str, str], str] = {
    # Added when the promotions feed started supplying the offer, not just the packshot.
    ("product", "promotion"): "JSON DEFAULT '{}'",
    # Added when composition started reporting which step it is on, so the workspace can
    # show real progress instead of an indeterminate spinner.
    ("generatedvisual", "progress"): "JSON DEFAULT NULL",
    # Added when one brief started producing a visual per output format instead of one
    # visual full stop. Existing rows keep NULL, which reads as the brief's own format —
    # which is exactly what they are, because it was the only one there was.
    ("generatedvisual", "format"): "VARCHAR DEFAULT NULL",
}


def _reconcile_db_schema(sync_conn) -> None:
    inspector = inspect(sync_conn)
    tables = set(inspector.get_table_names())
    for (table, column), ddl in _ADDED_COLUMNS.items():
        if table not in tables:
            continue  # create_all just made it, with the column already on it
        if column in {c["name"] for c in inspector.get_columns(table)}:
            continue
        sync_conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
        logger.info("added missing column %s.%s", table, column)

    # Remove obsolete columns in DB tables that no longer exist on SQLModel models,
    # preventing NOT NULL constraint errors from obsolete columns on existing DB files.
    for table_name in tables:
        if table_name not in SQLModel.metadata.tables:
            continue
        model_table = SQLModel.metadata.tables[table_name]
        model_col_names = set(model_table.columns.keys())
        db_cols = inspector.get_columns(table_name)
        for col in db_cols:
            col_name = col["name"]
            if col_name not in model_col_names:
                try:
                    sync_conn.execute(text(f"ALTER TABLE {table_name} DROP COLUMN {col_name}"))
                    logger.info("dropped obsolete column %s.%s", table_name, col_name)
                except Exception as e:
                    logger.warning("failed to drop obsolete column %s.%s: %s", table_name, col_name, e)


async def init_db() -> None:
    """Create tables and automatically seed Carrefour Romania brand details."""
    import models.core  # noqa: F401  (registers tables on SQLModel.metadata)
    from seed_carrefour import auto_seed_carrefour

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
        await conn.run_sync(_reconcile_db_schema)

    async with async_session_maker() as session:
        await auto_seed_carrefour(session)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session

