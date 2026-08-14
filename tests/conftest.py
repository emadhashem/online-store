import os

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from common.rate_limit import limiter
from email_utils.email_sender import get_email_sender

from database.base import Base
from database import models  # noqa: F401  registers all tables on Base.metadata
from database.async_config import get_async_db
from main import app

TEST_DATABASE_URL = os.environ["ASYNC_DATABASE_URL"]



class RecordingEmailSender:
    def __init__(self):
        self.verification_calls = []
        self.reset_calls = []

    def send_verification_email(self, to, token):
        self.verification_calls.append((to, token))

    def send_password_reset_email(self, to, token):
        self.reset_calls.append((to, token))


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    limiter.reset()


@pytest.fixture
def email_sender():
    return RecordingEmailSender()


@pytest.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine):
    async with test_engine.connect() as connection:
        await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        yield session
        await session.close()
        await connection.rollback()


@pytest.fixture
async def client(db_session, email_sender):
    async def _override_get_async_db():
        yield db_session

    async def _override_get_email_sender():
        return email_sender

    app.dependency_overrides[get_async_db] = _override_get_async_db
    app.dependency_overrides[get_email_sender] = _override_get_email_sender
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

