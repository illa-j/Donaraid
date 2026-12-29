from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.database.database_manager import DatabaseManager
from adapters.database.database_session import get_async_db


async def get_db_manager(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> DatabaseManager:
    return DatabaseManager(session)


DbDep = Annotated[DatabaseManager, Depends(get_db_manager)]
