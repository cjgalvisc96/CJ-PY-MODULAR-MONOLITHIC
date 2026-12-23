"""AI suggestion persistence on SQLAlchemy."""

from sqlalchemy import func, select

from todo_app.contexts.ai.domain.entities import (
    AiSuggestion,
    ModelIdentifier,
    PromptText,
    SuggestionId,
    SuggestionStatus,
)
from todo_app.contexts.ai.domain.repositories import SuggestionRepository
from todo_app.contexts.ai.infrastructure.models import AiSuggestionModel
from todo_app.contexts.shared.infrastructure.database import current_session


def _to_entity(model: AiSuggestionModel) -> AiSuggestion:
    return AiSuggestion(
        id=SuggestionId(model.id),
        prompt=PromptText(model.prompt),
        model=ModelIdentifier(model.model),
        status=SuggestionStatus(model.status),
        response=model.response,
        error=model.error,
    )


class SqlAlchemySuggestionRepository(SuggestionRepository):
    async def _find(self, suggestion_id: SuggestionId) -> AiSuggestionModel | None:
        model = await current_session().get(AiSuggestionModel, suggestion_id.value)
        return None if model is None or model.deleted_at is not None else model

    async def add(self, suggestion: AiSuggestion) -> None:
        session = current_session()
        session.add(
            AiSuggestionModel(
                id=suggestion.id.value,
                prompt=str(suggestion.prompt),
                model=str(suggestion.model),
                status=suggestion.status.value,
                response=suggestion.response,
                error=suggestion.error,
            )
        )
        await session.flush()

    async def get(self, suggestion_id: SuggestionId) -> AiSuggestion | None:
        model = await self._find(suggestion_id)
        return _to_entity(model) if model else None

    async def list(self, *, limit: int = 50, offset: int = 0) -> list[AiSuggestion]:
        statement = (
            select(AiSuggestionModel)
            .where(AiSuggestionModel.deleted_at.is_(None))
            .order_by(AiSuggestionModel.created_at.desc(), AiSuggestionModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_to_entity(model) for model in await current_session().scalars(statement)]

    async def count(self) -> int:
        statement = (
            select(func.count())
            .select_from(AiSuggestionModel)
            .where(AiSuggestionModel.deleted_at.is_(None))
        )
        return await current_session().scalar(statement) or 0

    async def update(self, suggestion: AiSuggestion) -> None:
        model = await self._find(suggestion.id)
        if model is None:
            raise ValueError(f"Suggestion not found for update: {suggestion.id}")
        model.status = suggestion.status.value
        model.response = suggestion.response
        model.error = suggestion.error
        await current_session().flush()
