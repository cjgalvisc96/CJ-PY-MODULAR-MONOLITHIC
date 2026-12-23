"""User persistence on SQLAlchemy."""

from sqlalchemy import func, select

from todo_app.contexts.shared.domain.value_objects import Email
from todo_app.contexts.shared.infrastructure.database import current_session
from todo_app.contexts.users.domain.entities import Role, User, UserId
from todo_app.contexts.users.domain.repositories import UserRepository
from todo_app.contexts.users.infrastructure.models import UserModel


def _to_entity(model: UserModel) -> User:
    return User(
        id=UserId(model.id),
        email=Email(model.email),
        full_name=model.full_name,
        role=Role.parse(model.role),
        is_active=model.is_active,
    )


class SqlAlchemyUserRepository(UserRepository):
    async def _find(self, user_id: UserId) -> UserModel | None:
        model = await current_session().get(UserModel, user_id.value)
        return None if model is None or model.deleted_at is not None else model

    async def add(self, user: User) -> None:
        session = current_session()
        session.add(
            UserModel(
                id=user.id.value,
                email=str(user.email),
                full_name=user.full_name,
                role=user.role.value,
                is_active=user.is_active,
            )
        )
        await session.flush()

    async def get(self, user_id: UserId) -> User | None:
        model = await self._find(user_id)
        return _to_entity(model) if model else None

    async def get_by_email(self, email: Email) -> User | None:
        statement = select(UserModel).where(
            UserModel.email == str(email), UserModel.deleted_at.is_(None)
        )
        model = await current_session().scalar(statement)
        return _to_entity(model) if model else None

    async def list(self, *, limit: int = 50, offset: int = 0) -> list[User]:
        statement = (
            select(UserModel)
            .where(UserModel.deleted_at.is_(None))
            .order_by(UserModel.created_at, UserModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_to_entity(model) for model in await current_session().scalars(statement)]

    async def count(self) -> int:
        statement = (
            select(func.count()).select_from(UserModel).where(UserModel.deleted_at.is_(None))
        )
        return await current_session().scalar(statement) or 0

    async def update(self, user: User) -> None:
        model = await self._find(user.id)
        if model is None:
            raise ValueError(f"User not found for update: {user.id}")
        model.email = str(user.email)
        model.full_name = user.full_name
        model.role = user.role.value
        model.is_active = user.is_active
        await current_session().flush()
