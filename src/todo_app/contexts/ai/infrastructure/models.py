from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from todo_app.contexts.shared.infrastructure.database import BaseModel


class AiSuggestionModel(BaseModel):
    """Persisted AI suggestion history."""

    __tablename__ = "ai_suggestions"

    prompt: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    response: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
