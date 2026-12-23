from uuid import uuid4

import pytest

from todo_app.presentation.api import background

pytestmark = pytest.mark.asyncio


async def test_generate_suggestion_in_background_persists(container):
    await background.generate_suggestion_in_background(container, uuid4(), "Suggest something")
    uow = container.shared.unit_of_work()
    async with uow.begin():
        stored = await container.ai.suggestion_repository().list()
    assert len(stored) == 1
    assert stored[0].status.value == "completed"


async def test_generate_suggestion_in_background_persists_llm_failure(container):
    from todo_app.contexts.ai.domain.ports import LlmClient

    class _Boom(LlmClient):
        async def complete(self, prompt, model):
            raise RuntimeError("bedrock down")

    container.ai.llm_client.override(_Boom())
    await background.generate_suggestion_in_background(container, uuid4(), "go")
    container.ai.llm_client.reset_override()
    async with container.shared.unit_of_work().begin():
        stored = await container.ai.suggestion_repository().list()
    assert stored[0].status.value == "failed"
    assert stored[0].error == "bedrock down"


async def test_generate_suggestion_in_background_swallows_errors(container):
    # A failure outside the LLM call (here: the tasks contract) must be logged, not raised.
    class _BrokenTaskService:
        async def list_tasks_for_owner(self, owner_id, *, limit=20):
            raise RuntimeError("db down")

    container.tasks.task_service.override(_BrokenTaskService())
    await background.generate_suggestion_in_background(container, uuid4(), "go")
    container.tasks.task_service.reset_override()
