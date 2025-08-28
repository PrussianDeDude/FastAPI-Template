from collections.abc import AsyncGenerator
from typing import Any

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.core import database_session
from src.core.security.jwt import JWTTokenPayload, verify_jwt_token
from src.endpoints.user.models import RoleModel

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login/")


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with database_session.get_async_session() as session:
        yield session


async def get_current_user(
    token: str = Depends(oauth2_scheme),
) -> JWTTokenPayload:
    token_payload = verify_jwt_token(token)

    return token_payload


def require_roles(allowed_roles: list[RoleModel]) -> Any:
    async def role_dependency(current_user: JWTTokenPayload = Depends(get_current_user)) -> JWTTokenPayload:
        if RoleModel(current_user.role) not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have enough privileges",
            )
        return current_user

    return Depends(role_dependency)
