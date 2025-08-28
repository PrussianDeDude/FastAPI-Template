import time

import faker
import pytest
from fastapi import status
from freezegun import freeze_time
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from domain.repositories.refresh_token import RefreshTokenEntry
from src.core.config import get_settings
from src.core.security.jwt import JWTTokenPayload, verify_jwt_token
from src.endpoints.auth.models import AccessTokenResponse
from src.endpoints.user.models import UserModel
from tests.conftest import DEFAULT_PASSWORD


@pytest.mark.asyncio(loop_scope="session")
@freeze_time("1970-01-01")
async def test_login_status_code_and_response_success(
    client: AsyncClient,
    default_user: UserModel,
) -> None:
    response = await client.post(
        "/auth/login/",
        data={
            "username": default_user.username,
            "password": DEFAULT_PASSWORD,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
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
@freeze_time("1970-01-01")
async def test_login_returns_valid_jwt_access_token(
    client: AsyncClient,
    default_user: UserModel,
) -> None:
    response = await client.post(
        "/auth/login/",
        data={
            "username": default_user.username,
            "password": DEFAULT_PASSWORD,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    now = int(time.time())
    data = response.json()
    expected_jwt_payload = JWTTokenPayload(
        iss=get_settings().security.jwt_issuer,
        sub=str(default_user.user_id),
        iat=now,
        exp=now + get_settings().security.jwt_access_token_expire_secs,
        role=default_user.role.value,
    )
    token_payload = verify_jwt_token(data["access_token"])

    assert token_payload == expected_jwt_payload


@pytest.mark.asyncio(loop_scope="session")
@freeze_time("1970-01-01")
async def test_login_refresh_token_exists_in_database(
    client: AsyncClient,
    default_user: UserModel,
    session: AsyncSession,
) -> None:
    response = await client.post(
        "/auth/login/",
        data={
            "username": default_user.username,
            "password": DEFAULT_PASSWORD,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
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
async def test_login_non_existing_user_failed(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/auth/login/",
        data={
            "username": faker.Faker().user_name(),
            "password": DEFAULT_PASSWORD,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"code": 30001, "message": "Authorization error"}


@pytest.mark.asyncio(loop_scope="session")
async def test_login_failed_wrong_password(
    client: AsyncClient,
    default_user: UserModel,
) -> None:
    response = await client.post(
        "/auth/login/",
        data={
            "username": default_user.username,
            "password": faker.Faker().password(),
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"code": 30002, "message": "Authorization error"}
