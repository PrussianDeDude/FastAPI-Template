import time
import uuid

import pytest
from fastapi import HTTPException
from freezegun import freeze_time
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.security import jwt
from src.core.security.jwt import JWTToken, JWTTokenPayload
from src.endpoints.user.models import RoleModel


def test_jwt_access_token_can_be_decoded_back_into_user_id(
    session: AsyncSession,
) -> None:
    user_id = uuid.uuid4()
    token = jwt.create_jwt_token(user_id, RoleModel.USER)

    payload = jwt.verify_jwt_token(token.access_token)
    assert payload.sub == str(user_id)


@freeze_time("1970-01-01")
def test_jwt_payload_is_correct(
    session: AsyncSession,
) -> None:
    user_id = uuid.uuid4()
    token = jwt.create_jwt_token(user_id, RoleModel.USER)

    expected_jwt_token = JWTToken(
        access_token=token.access_token,
        payload=JWTTokenPayload(
            sub=str(user_id),
            iat=int(time.time()),
            exp=int(time.time()) + get_settings().security.jwt_access_token_expire_secs,
            iss=get_settings().security.jwt_issuer,
            role=RoleModel.USER.value,
        ),
    )

    assert token == expected_jwt_token


def test_jwt_error_after_exp_time(
    session: AsyncSession,
) -> None:
    user_id = uuid.uuid4()
    with freeze_time("1970-01-01"):
        token = jwt.create_jwt_token(user_id, RoleModel.USER)
    with freeze_time("1970-02-01"):
        with pytest.raises(HTTPException) as exc:
            jwt.verify_jwt_token(token.access_token)

        assert exc.value.detail == "Signature has expired"


def test_jwt_error_with_invalid_token() -> None:
    with pytest.raises(HTTPException) as exc:
        jwt.verify_jwt_token("invalid")

    assert exc.value.detail == "Not enough segments"


def test_jwt_error_with_invalid_issuer(
    session: AsyncSession,
) -> None:
    user_id = uuid.uuid4()
    token = jwt.create_jwt_token(user_id, RoleModel.USER)

    get_settings().security.jwt_issuer = "another_issuer"

    with pytest.raises(HTTPException) as exc:
        jwt.verify_jwt_token(token.access_token)

    assert exc.value.detail == "Invalid issuer"


def test_jwt_error_with_invalid_secret_key(
    session: AsyncSession,
) -> None:
    user_id = uuid.uuid4()
    token = jwt.create_jwt_token(user_id, RoleModel.USER)

    get_settings().security.jwt_secret_key = SecretStr("another_secret_key")

    with pytest.raises(HTTPException) as exc:
        jwt.verify_jwt_token(token.access_token)

    assert exc.value.detail == "Signature verification failed"
