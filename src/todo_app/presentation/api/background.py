"""FastAPI background-task definitions; each runs in its own Unit of Work."""

import logging
from typing import TYPE_CHECKING

from todo_app.contexts.ai.application.dto.suggestion_dto import GenerateSuggestionInput

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.core.di.container import ApplicationContainer

logger = logging.getLogger("todo_app.background")


async def generate_suggestion_in_background(
    container: ApplicationContainer, owner_id: UUID, instruction: str
) -> None:
    """Async AI suggestion generation dispatched off the request path."""
    command = container.ai.generate_suggestion_command()
    async with container.shared.unit_of_work().begin():
        try:
            await command.execute(
                GenerateSuggestionInput(owner_id=owner_id, instruction=instruction)
            )
        except Exception:
            logger.exception("background suggestion generation failed")


async def notify(message: str) -> None:
    """Placeholder notification dispatch (e.g. email/SNS in the cloud)."""
    logger.info("notification: %s", message)
