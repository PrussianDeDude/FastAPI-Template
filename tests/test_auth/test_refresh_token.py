import time

import faker
import pytest
from freezegun import freeze_time
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from domain.repositories.refresh_token import RefreshTokenEntry
from src.core.config import get_settings
from src.endpoints.auth.models import AccessTokenResponse
from src.endpoints.user.models import UserModel


@pytest.mark.asyncio(loop_scope="session")
async def test_refresh_token_success_response_status_code(
    client: AsyncClient,
    default_user: UserModel,
    default_token: AccessTokenResponse,
) -> None:
    response = await client.post(
        "/auth/refresh-token/",
        json={
            "refresh_token": default_token.refresh_token,
        },
    )

    data = response.json()
    expected_access_token_response = AccessTokenResponse(
        token_type="Bearer",
        access_token=data["access_token"],
        expires_at=int(time.time()) + get_settings().security.jwt_access_token_expire_secs,
        refresh_token=data["refresh_token"],
        refresh_token_expires_at=int(time.time()) + get_settings().security.jwt_refresh_token_expire_secs,
    )
    token = AccessTokenResponse.model_validate(response.json())

    assert response.status_code == status.HTTP_200_OK
    assert token == expected_access_token_response


@pytest.mark.asyncio(loop_scope="session")
async def test_refresh_token_success_new_refresh_token_in_database(
    client: AsyncClient,
    default_user: UserModel,
    default_token: AccessTokenResponse,
    session: AsyncSession,
) -> None:
    response = await client.post(
        "/auth/refresh-token/",
        json={
            "refresh_token": default_token.refresh_token,
        },
    )

    data = response.json()
    expected_refresh_token_entry = RefreshTokenEntry(
        refresh_token=data["refresh_token"],
        used=False,
        expires_at=int(time.time()) + get_settings().security.jwt_refresh_token_expire_secs,
        user_id=default_user.user_id,
    )
    refresh_token = await RefreshTokenEntry.fetch_refresh_token(data["refresh_token"], session)

    assert refresh_token is not None
    assert refresh_token == expected_refresh_token_entry


@pytest.mark.asyncio(loop_scope="session")
async def test_refresh_token_fails_token_does_not_exist(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/auth/refresh-token/",
        json={
            "refresh_token": faker.Faker().word(),
        },
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"code": 30003, "message": "Authorization error"}


@pytest.mark.asyncio(loop_scope="session")
@freeze_time("2030-01-01")
async def test_refresh_token_fails_token_expired(
    client: AsyncClient,
    default_token: AccessTokenResponse,
) -> None:
    response = await client.post(
        "/auth/refresh-token/",
        json={
            "refresh_token": default_token.refresh_token,
        },
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"code": 30004, "message": "Authorization error"}


@pytest.mark.asyncio(loop_scope="session")
async def test_refresh_token_fails_token_already_used(
    client: AsyncClient,
    default_user: UserModel,
    default_token: AccessTokenResponse,
) -> None:
    for _ in range(2):
        response = await client.post(
            "/auth/refresh-token/",
            json={
                "refresh_token": default_token.refresh_token,
            },
        )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"code": 30005, "message": "Authorization error"}
