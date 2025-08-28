from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from domain.handlers.user.delete_user import DeleteUserCommand, DeleteUserCommandHandler
from domain.handlers.user.get_user import GetUserQuery, GetUserQueryHandler
from src.core.security.jwt import JWTTokenPayload
from src.endpoints.dependencies import get_current_user, get_session, require_roles
from src.endpoints.user.models import RoleModel, UserModel

user_router = APIRouter(prefix="/user", tags=["user"])


@user_router.get(
    "/me/",
    response_model=UserModel,
    description="Get user info",
    status_code=200,
)
async def get_me(
    current_user: JWTTokenPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> UserModel:
    query = GetUserQuery(user_id=UUID(current_user.sub))
    entry = await GetUserQueryHandler(session).handle(query)

    return UserModel.from_entry(entry)

@user_router.get(
    "/{user_id}/",
    response_model=UserModel,
    description="Get user by id",
    status_code=200,
)
async def get_user_by_id(
        user_id: Annotated[UUID, Path(title="The UUID of the user to delete")],
        _current_user: JWTTokenPayload = require_roles([RoleModel.ADMIN]),
        session: AsyncSession = Depends(get_session),
) -> UserModel:
    query = GetUserQuery(user_id=user_id)
    entry = await GetUserQueryHandler(session).handle(query)
    return UserModel.from_entry(entry)

@user_router.delete(
    "/{user_id}/",
    description="Delete user by id",
    status_code=200,
)
async def delete_user(
    user_id: Annotated[UUID, Path(title="The UUID of the user to delete")],
    _current_user: JWTTokenPayload = require_roles([RoleModel.ADMIN]),
    session: AsyncSession = Depends(get_session),
) -> None:
    command = DeleteUserCommand(user_id=user_id)
    await DeleteUserCommandHandler(session).handle(command)
