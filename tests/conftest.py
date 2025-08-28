import logging
import pathlib
import uuid
from collections.abc import AsyncGenerator

import faker
import pytest
import pytest_asyncio
import sqlalchemy
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from domain.repositories.base import Base
from domain.repositories.user import RoleEntry, UserEntry
from src.core import database_session
from src.core.config import get_settings
from src.core.security.password import get_password_hash
from src.endpoints.auth.models import AccessTokenResponse
from src.endpoints.user.models import UserModel
from src.main import app

env_path = pathlib.Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)


DEFAULT_PASSWORD = "DUMMY_PASSWORD"


@pytest_asyncio.fixture(scope="session", autouse=True)
async def fixture_setup_new_test_database() -> None:
    worker_name = uuid.uuid4().hex
    test_database_name = f"test_database_{worker_name}"

    conn = await database_session._ASYNC_ENGINE.connect()
    await conn.execution_options(isolation_level="AUTOCOMMIT")
    await conn.execute(sqlalchemy.text(f'DROP DATABASE IF EXISTS "{test_database_name}"'))
    await conn.execute(sqlalchemy.text(f'CREATE DATABASE "{test_database_name}"'))
    await conn.close()

    session_monkey_patch = pytest.MonkeyPatch()
    session_monkey_patch.setenv("DATABASE__DATABASE", test_database_name)
    session_monkey_patch.setenv("SECURITY__JWT_PASSWORD_BCRYPT_ROUNDS", "4")

    get_settings.cache_clear()

    engine = database_session.new_async_engine(get_settings())

    session_monkey_patch.setattr(
        database_session,
        "_ASYNC_ENGINE",
        engine,
    )

    session_monkey_patch.setattr(
        database_session,
        "_ASYNC_SESSION_MAKER",
        async_sessionmaker(engine, expire_on_commit=False),
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@pytest_asyncio.fixture(scope="function", autouse=True)
async def fixture_clean_get_settings_between_tests() -> AsyncGenerator[None]:
    yield

    get_settings.cache_clear()


@pytest_asyncio.fixture(scope="function", name="session")
async def fixture_session_with_rollback(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncSession]:
    connection = await database_session._ASYNC_ENGINE.connect()
    transaction = await connection.begin()

    session = AsyncSession(bind=connection, expire_on_commit=False)

    monkeypatch.setattr(
        database_session,
        "get_async_session",
        lambda: session,
    )

    yield session

    logging.critical("Rolling back transaction")
    await session.close()
    await transaction.rollback()
    await connection.close()


@pytest_asyncio.fixture(scope="function", name="client")
async def fixture_client() -> AsyncGenerator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as aclient:
        aclient.headers.update({"Host": "localhost"})
        yield aclient


@pytest_asyncio.fixture(scope="function", name="default_user")
async def fixture_default_user(
    client: AsyncClient,
) -> AsyncGenerator[UserModel]:
    response = await client.post(
        "/auth/register/",
        json={
            "email": faker.Faker().email(),
            "username": faker.Faker().user_name(),
            "password": DEFAULT_PASSWORD,
        },
    )

    model = UserModel.model_validate(response.json())

    yield model


@pytest_asyncio.fixture(scope="function", name="default_token")
async def fixture_default_token(
    client: AsyncClient,
    default_user: UserModel,
) -> AsyncGenerator[AccessTokenResponse]:
    response = await client.post(
        "/auth/login/",
        data={
            "username": default_user.username,
            "password": DEFAULT_PASSWORD,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    data = response.json()

    yield AccessTokenResponse.model_validate(data)


@pytest_asyncio.fixture(scope="function", name="default_admin_user")
async def fixture_default_admin_user(
    session: AsyncSession,
) -> AsyncGenerator[UserModel]:
    user = await UserEntry.insert(
        faker.Faker().user_name(),
        faker.Faker().email(),
        get_password_hash(DEFAULT_PASSWORD),
        RoleEntry.ADMIN,
        session,
    )

    assert user is not None, "Failed to insert default admin user"

    yield UserModel.from_entry(user)


@pytest_asyncio.fixture(scope="function", name="default_admin_token")
async def fixture_default_admin_token(
    client: AsyncClient,
    default_admin_user: UserModel,
) -> AsyncGenerator[AccessTokenResponse]:
    response = await client.post(
        "/auth/login/",
        data={
            "username": default_admin_user.username,
            "password": DEFAULT_PASSWORD,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    data = response.json()

    yield AccessTokenResponse.model_validate(data)
