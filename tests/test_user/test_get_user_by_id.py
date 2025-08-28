import uuid

import faker
import pytest
from fastapi import status
from httpx import AsyncClient

from src.endpoints.auth.models import AccessTokenResponse
from src.endpoints.user.models import UserModel


@pytest.mark.asyncio(loop_scope="session")
async def test_get_user_by_id_successfully_correct_data(
    client: AsyncClient,
    default_admin_user: UserModel,
    default_admin_token: AccessTokenResponse,
) -> None:
    response = await client.post(
        "/auth/register/",
        json={
            "email": faker.Faker().email(),
            "username": faker.Faker().user_name(),
            "password": faker.Faker().password(),
        },
    )

    data = response.json()
    user = UserModel.model_validate(data)

    response = await client.get(
        f"/user/{user.user_id}/",
        headers={
            "Authorization": f"Bearer {default_admin_token.access_token}",
        },
    )
    data = response.json()
    current_user = UserModel.model_validate(data)

    assert response.status_code == status.HTTP_200_OK
    assert user == current_user


@pytest.mark.asyncio(loop_scope="session")
async def test_get_user_by_id_failed_forbidden(
    client: AsyncClient,
    default_user: UserModel,
    default_token: AccessTokenResponse,
) -> None:
    response = await client.post(
        "/auth/register/",
        json={
            "email": faker.Faker().email(),
            "username": faker.Faker().user_name(),
            "password": faker.Faker().password(),
        },
    )

    data = response.json()
    user = UserModel.model_validate(data)

    response = await client.get(
        f"/user/{user.user_id}/",
        headers={
            "Authorization": f"Bearer {default_token.access_token}",
        },
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json() == {"detail":"You do not have enough privileges"}


@pytest.mark.asyncio(loop_scope="session")
async def test_get_not_existed_user_by_id(
        client: AsyncClient,
        default_admin_user: UserModel,
        default_admin_token: AccessTokenResponse,
) -> None:

    response = await client.get(
        f"/user/{uuid.uuid4()}/",
        headers={
            "Authorization": f"Bearer {default_admin_token.access_token}",
        },
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"code": 20001, "message": "User not found"}
