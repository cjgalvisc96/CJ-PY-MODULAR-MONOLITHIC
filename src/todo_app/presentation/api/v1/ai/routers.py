from fastapi import APIRouter, BackgroundTasks, Depends

from todo_app.contexts.shared.application.request_context import RequestContext
from todo_app.core.container import ApplicationContainer
from todo_app.presentation.api import background
from todo_app.presentation.api.dependencies import get_container, get_request_context
from todo_app.presentation.api.pagination import PageResponse
from todo_app.presentation.api.v1.ai.serializers import (
    GenerateSuggestionRequest,
    SuggestionResponse,
)

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/suggestions", response_model=SuggestionResponse | None)
async def generate_suggestion(
    payload: GenerateSuggestionRequest,
    background_tasks: BackgroundTasks,
    ctx: RequestContext = Depends(get_request_context),
    container: ApplicationContainer = Depends(get_container),
) -> SuggestionResponse | None:
    """Generate an AI task suggestion; pass ``background=true`` to dispatch it off-request."""
    if payload.background:
        background_tasks.add_task(
            background.generate_suggestion_in_background,
            container,
            payload.owner_id,
            payload.instruction,
        )
        return None

    command = container.ai.generate_suggestion_command()
    async with container.shared.unit_of_work().begin():
        result = await command.execute(payload.to_input())
    return SuggestionResponse.from_output(result)


@router.get("/suggestions", response_model=PageResponse[SuggestionResponse])
async def list_suggestions(
    limit: int = 50,
    offset: int = 0,
    ctx: RequestContext = Depends(get_request_context),
    container: ApplicationContainer = Depends(get_container),
) -> PageResponse[SuggestionResponse]:
    query = container.ai.list_suggestions_query()
    async with container.shared.unit_of_work().begin():
        page = await query.execute(limit=limit, offset=offset)
    return PageResponse.from_page(page, SuggestionResponse.from_output)
