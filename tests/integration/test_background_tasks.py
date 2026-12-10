import pytest

from todo_app.contexts.shared.application.request_context import RequestContext
from todo_app.presentation.api import background

pytestmark = pytest.mark.asyncio


async def test_generate_suggestion_in_background_persists(container, tenant_id):
    ctx = RequestContext(tenant_id=tenant_id, user_id=None, roles=frozenset({"member"}))
    from uuid import uuid4

    await background.generate_suggestion_in_background(container, ctx, uuid4(), "Suggest something")
    uow = container.shared.unit_of_work()
    async with uow.begin(tenant_id):
        stored = await container.ai.suggestion_repository().list()
    assert len(stored) == 1
    assert stored[0].status.value == "completed"


async def test_generate_suggestion_in_background_persists_llm_failure(container, tenant_id):
    from todo_app.contexts.ai.domain.ports.llm_client import LlmClient

    class _Boom(LlmClient):
        async def complete(self, prompt, model):
            raise RuntimeError("bedrock down")

    container.ai.llm_client.override(_Boom())
    ctx = RequestContext(tenant_id=tenant_id, user_id=None, roles=frozenset({"member"}))
    from uuid import uuid4

    await background.generate_suggestion_in_background(container, ctx, uuid4(), "go")
    container.ai.llm_client.reset_override()
    async with container.shared.unit_of_work().begin(tenant_id):
        stored = await container.ai.suggestion_repository().list()
    assert stored[0].status.value == "failed"
    assert stored[0].error == "bedrock down"


async def test_generate_suggestion_in_background_swallows_errors(container, tenant_id):
    # A failure outside the LLM call (here: the task read port) must be logged, not raised.
    class _BrokenTaskRead:
        async def list_for_owner(self, owner_id, *, limit=20):
            raise RuntimeError("db down")

    container.task_read_port.override(_BrokenTaskRead())
    ctx = RequestContext(tenant_id=tenant_id, user_id=None, roles=frozenset({"member"}))
    from uuid import uuid4

    await background.generate_suggestion_in_background(container, ctx, uuid4(), "go")
    container.task_read_port.reset_override()


async def test_notify_runs():
    await background.notify("hello")
