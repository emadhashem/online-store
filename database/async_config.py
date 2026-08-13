from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from typing import AsyncGenerator, Annotated
from fastapi import Depends
from common.settings import get_settings

settings = get_settings()

ASYNC_SQLALCHEMY_DATABASE_URL = settings.async_database_url


async_engine = create_async_engine(
    ASYNC_SQLALCHEMY_DATABASE_URL, echo=True, pool_pre_ping=True
)


AsyncSessionLocal = async_sessionmaker(
    bind=async_engine, expire_on_commit=False, class_=AsyncSession
)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
        

async_db_dependency = Annotated[AsyncSession, Depends(get_async_db)]