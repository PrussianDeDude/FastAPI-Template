import enum
import uuid
from datetime import datetime
from typing import Self

from sqlalchemy import DateTime, exists, select, update
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import String, Uuid

from domain.repositories.base import Base


class RoleEntry(enum.Enum):
    ADMIN = "admin"
    USER = "user"


class UserEntry(Base):
    __tablename__ = "user_accounts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(),
        primary_key=True,
        default=lambda _: uuid.uuid4(),
    )
    username: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        unique=True,
        index=True,
    )
    email: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        unique=True,
        index=True,
    )
    role: Mapped[RoleEntry] = mapped_column(
        SQLEnum(RoleEntry, name="role", native_enum=True),
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    refresh_tokens: Mapped[list["RefreshTokenEntry"]] = relationship(
        "RefreshTokenEntry",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @classmethod
    async def fetch_by_identification(
        cls,
        identification: str,
        session: AsyncSession,
    ) -> Self | None:
        statement = select(cls).where((cls.email == identification) | (cls.username == identification))

        result = await session.execute(statement)
        user_entry = result.scalar_one_or_none()

        return user_entry

    @classmethod
    async def fetch_by_id(
        cls,
        user_id: uuid.UUID,
        session: AsyncSession,
    ) -> Self | None:
        statement = select(cls).where(cls.user_id == user_id)

        result = await session.execute(statement)
        user_entry = result.scalar_one_or_none()
        return user_entry

    @classmethod
    async def exists(
        cls,
        username: str,
        email: str,
        session: AsyncSession,
    ) -> bool:
        statement = select(exists().where((cls.username == username) | (cls.email == email)))

        result = await session.execute(statement)
        return bool(result.scalar())

    @classmethod
    async def insert(
        cls,
        username: str,
        email: str,
        hashed_password: str,
        role: RoleEntry,
        session: AsyncSession,
    ) -> Self | None:
        statement = (
            insert(cls)
            .values(
                username=username,
                email=email,
                hashed_password=hashed_password,
                role=role,
            )
            .on_conflict_do_nothing()
            .returning(cls)
        )

        result = await session.execute(statement)
        await session.commit()

        return result.scalar_one_or_none()

    @classmethod
    async def delete_by_id(
        cls,
        user_id: uuid.UUID,
        session: AsyncSession,
    ) -> Self | None:
        statement = update(cls).where(cls.user_id == user_id).values(deleted_at=datetime.now()).returning(cls)

        result = await session.execute(statement)
        await session.commit()

        return result.scalar_one_or_none()


from domain.repositories.refresh_token import RefreshTokenEntry  # noqa: E402
