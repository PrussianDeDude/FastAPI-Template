from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from domain.handlers.user.user_errors import UserNotFoundException
from domain.repositories.user import UserEntry


class DeleteUserCommand(BaseModel):
    user_id: UUID


class DeleteUserCommandHandler:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def handle(self, command: DeleteUserCommand) -> None:
        user = await UserEntry.delete_by_id(command.user_id, self.session)

        if user is None:
            raise UserNotFoundException(command.user_id)
