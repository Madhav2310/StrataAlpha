"""Database session management — lazy initialization to avoid import-time connections."""



from collections.abc import AsyncGenerator

from functools import lru_cache



from sqlalchemy import create_engine

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from sqlalchemy.orm import Session, sessionmaker



from apps.api.app.config import get_settings





@lru_cache

def get_sync_engine():

    """Create synchronous engine for migrations and scripts."""

    settings = get_settings()

    return create_engine(

        settings.database_url,

        echo=settings.debug,

        pool_size=5,

        max_overflow=10,

        pool_pre_ping=True,

    )





@lru_cache

def get_async_engine():

    """Create async engine for the API server."""

    settings = get_settings()

    return create_async_engine(

        settings.async_database_url,

        echo=settings.debug,

        pool_size=20,

        max_overflow=10,

        pool_pre_ping=True,

    )





def get_sync_session_factory() -> sessionmaker:

    """Lazy sync session factory."""

    return sessionmaker(bind=get_sync_engine(), class_=Session, expire_on_commit=False)





def get_async_session_factory() -> async_sessionmaker:

    """Lazy async session factory."""

    return async_sessionmaker(

        bind=get_async_engine(),

        class_=AsyncSession,

        expire_on_commit=False,

    )





# Convenience aliases (lazy — only connect when actually called)

class SyncSessionLocal:

    """Callable that returns a sync session. Use as context manager."""



    def __enter__(self):

        factory = get_sync_session_factory()

        self._session = factory()

        return self._session



    def __exit__(self, exc_type, exc_val, exc_tb):

        if exc_type:

            self._session.rollback()

        self._session.close()



    def __call__(self):

        factory = get_sync_session_factory()

        return factory()





async def get_db_session() -> AsyncGenerator[AsyncSession, None]:

    """FastAPI dependency that yields an async database session."""

    factory = get_async_session_factory()

    async with factory() as session:

        try:

            yield session

            await session.commit()

        except Exception:

            await session.rollback()

            raise

        finally:

            await session.close()


