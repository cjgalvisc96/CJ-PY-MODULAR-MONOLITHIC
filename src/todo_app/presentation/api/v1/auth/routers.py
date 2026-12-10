from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from todo_app.contexts.shared.application.request_context import RequestContext
from todo_app.presentation.api.dependencies import get_request_context

router = APIRouter(prefix="/auth", tags=["auth"])


class IdentityResponse(BaseModel):
    user_id: UUID | None
    roles: list[str]


@router.get("/me", response_model=IdentityResponse)
async def me(ctx: RequestContext = Depends(get_request_context)) -> IdentityResponse:
    """The identity and roles the API resolved from the caller's token."""
    return IdentityResponse(user_id=ctx.user_id, roles=sorted(ctx.roles))
