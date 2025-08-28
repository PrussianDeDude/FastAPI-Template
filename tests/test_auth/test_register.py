import faker
import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from domain.repositories.user import UserEntry
from src.endpoints.user.models import RoleModel, UserModel


@pytest.mark.asyncio(loop_scope="session")
async def test_register_new_user_status_code(
    client: AsyncClient,
) -> None:
    email = faker.Faker().email()
    username = faker.Faker().user_name()
    response = await client.post(
        "/auth/register/",
        json={
            "email": email,
            "username": username,
            "password": faker.Faker().password(),
        },
    )
    data = response.json()
    expected_user = UserModel(
        user_id=data["user_id"],
        username=username,
        email=email,
        role=RoleModel.USER,
    )
    user = UserModel.model_validate(data)

    assert response.status_code == status.HTTP_201_CREATED
    assert user == expected_user


@pytest.mark.asyncio(loop_scope="session")
async def test_register_new_user_creates_record_in_database(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    response = await client.post(
        "/auth/register/",
        json={
            "email": faker.Faker().email(),
            "username": faker.Faker().user_name(),
            "password": faker.Faker().password(),
        },
    )

    model = UserModel.model_validate(response.json())
    entry = await UserEntry.fetch_by_id(model.user_id, session)

    assert entry is not None, "User entry was not created in the database"
    assert model == UserModel.from_entry(entry)


@pytest.mark.asyncio(loop_scope="session")
async def test_register_new_user_cannot_create_already_created_user(
    client: AsyncClient,
) -> None:
    email = faker.Faker().email()
    username = faker.Faker().user_name()

    _ = await client.post(
        "/auth/register/",
        json={
            "email": email,
            "username": username,
            "password": faker.Faker().password(),
        },
    )

    response_bad_email = await client.post(
        "/auth/register/",
        json={
            "email": email,
            "username": faker.Faker().user_name(),
            "password": faker.Faker().password(),
        },
    )

    response_bad_username = await client.post(
        "/auth/register/",
        json={
            "email": faker.Faker().email(),
            "username": username,
            "password": faker.Faker().password(),
        },
    )

    assert response_bad_email.status_code == status.HTTP_400_BAD_REQUEST
    assert response_bad_username.status_code == status.HTTP_400_BAD_REQUEST
    assert response_bad_username.json() == {"code": 30006, "message": "Authorization error"}
