import contextlib
import os
from typing import AsyncIterator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import (AsyncConnection,
                                    AsyncSession,
                                    async_sessionmaker,
                                    create_async_engine)
from sqlalchemy.orm import sessionmaker

ASYNC_SQLALCHEMY_DATABASE_URL = os.getenv("ASYNC_SQLALCHEMY_DATABASE_URL")
SQLALCHEMY_DATABASE_URL = os.getenv("SQLALCHEMY_DATABASE_URL")

engine = create_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class DatabaseSessionManager:
    def __init__(self, host: str):
        self._engine = create_async_engine(host,
                                           echo=False,
                                           pool_pre_ping=True)
        self._sessionmaker = async_sessionmaker(autocommit=False,
                                                autoflush=False,
                                                bind=self._engine,
                                                expire_on_commit=False,
                                                class_=AsyncSession)

    async def close(self):
        if self._engine is None:
            raise Exception("DatabaseSessionManager is not initialized")
        await self._engine.dispose()

        self._engine = None
        self._sessionmaker = None

    @contextlib.asynccontextmanager
    async def connect(self) -> AsyncIterator[AsyncConnection]:
        if self._engine is None:
            raise Exception("DatabaseSessionManager is not initialized")

        async with self._engine.begin() as connection:
            try:
                yield connection
            except Exception:
                await connection.rollback()
                raise

    @contextlib.asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        if self._sessionmaker is None:
            raise Exception("DatabaseSessionManager is not initialized")

        session = self._sessionmaker()
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


SessionManager = DatabaseSessionManager(ASYNC_SQLALCHEMY_DATABASE_URL)


async def get_async_db():
    async with SessionManager.session() as session:
        yield session
