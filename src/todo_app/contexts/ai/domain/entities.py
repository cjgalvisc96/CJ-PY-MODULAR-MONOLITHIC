"""AiSuggestion aggregate (one prompt → response interaction) and its value objects."""

from dataclasses import dataclass
from enum import StrEnum

from todo_app.contexts.ai.domain.exceptions import InvalidModelIdentifierError, InvalidPromptError
from todo_app.contexts.shared.domain.entities import AggregateRoot, EntityId
from todo_app.contexts.shared.domain.exceptions import DomainValidationError


class SuggestionId(EntityId):
    """Identity of an AiSuggestion aggregate."""


@dataclass(frozen=True, slots=True)
class ModelIdentifier:
    """An opaque model id; the domain stays unaware it names an AWS resource."""

    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise InvalidModelIdentifierError()

    def __str__(self) -> str:
        return self.value


_MAX_PROMPT_CHARS = 8000


@dataclass(frozen=True, slots=True)
class PromptText:
    value: str

    def __post_init__(self) -> None:
        text = self.value.strip()
        if not text:
            raise InvalidPromptError("Prompt must not be empty")
        if len(text) > _MAX_PROMPT_CHARS:
            raise InvalidPromptError(f"Prompt exceeds {_MAX_PROMPT_CHARS} characters")
        object.__setattr__(self, "value", text)

    def __str__(self) -> str:
        return self.value


class SuggestionStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(eq=False)
class AiSuggestion(AggregateRoot):
    id: SuggestionId
    prompt: PromptText
    model: ModelIdentifier
    status: SuggestionStatus = SuggestionStatus.PENDING
    response: str | None = None
    error: str | None = None

    def __post_init__(self) -> None:
        super().__init__()

    @classmethod
    def request(
        cls,
        *,
        prompt: PromptText,
        model: ModelIdentifier,
        suggestion_id: SuggestionId | None = None,
    ) -> AiSuggestion:
        return cls(
            id=suggestion_id or SuggestionId.generate(),
            prompt=prompt,
            model=model,
        )

    def complete(self, response: str) -> None:
        if not response.strip():
            raise DomainValidationError("AI response must not be empty")
        self.response = response
        self.status = SuggestionStatus.COMPLETED

    def fail(self, error: str) -> None:
        self.error = error
        self.status = SuggestionStatus.FAILED
