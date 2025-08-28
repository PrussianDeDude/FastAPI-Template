from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from domain.handlers.auth.auth_errors import EmailAlreadyUsedException
from domain.repositories.user import RoleEntry, UserEntry
from src.core.security.password import get_password_hash


class RegisterUserCommand(BaseModel):
    username: str
    email: str
    password: str


class RegisterUserCommandHandler:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def handle(self, command: RegisterUserCommand) -> UserEntry:
        hashed_password = get_password_hash(command.password)
        user = await UserEntry.insert(command.username, command.email, hashed_password, RoleEntry.USER, self.session)

        if user is None:
            raise EmailAlreadyUsedException(command.email, command.username)

        return user
