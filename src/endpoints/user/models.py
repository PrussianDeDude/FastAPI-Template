import enum
import uuid
from typing import Self

from pydantic import BaseModel

from domain.repositories.user import RoleEntry, UserEntry


class RoleModel(enum.Enum):
    ADMIN = "admin"
    USER = "user"

    @classmethod
    def from_entry(cls, entry: RoleEntry) -> Self:
        return cls(entry.value)


class UserModel(BaseModel):
    user_id: uuid.UUID
    username: str
    email: str
    role: RoleModel

    @classmethod
    def from_entry(cls, entry: UserEntry) -> Self:
        return cls(
            user_id=entry.user_id,
            username=entry.username,
            email=entry.email,
            role=RoleModel.from_entry(entry.role),
        )
