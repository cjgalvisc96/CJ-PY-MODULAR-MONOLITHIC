from uuid import uuid4

import pytest

from tests.support.fakes import FakeLlmClient, FakeSuggestionRepository, FakeTaskRead
from todo_app.contexts.ai.application.commands.generate_task_suggestion import (
    GenerateTaskSuggestionCommand,
)
from todo_app.contexts.ai.application.dto.suggestion_dto import GenerateSuggestionInput
from todo_app.contexts.ai.application.ports.task_read_port import TaskBrief
from todo_app.contexts.ai.application.queries.list_suggestions import ListSuggestionsQuery

pytestmark = pytest.mark.asyncio


@pytest.fixture
def repo():
    return FakeSuggestionRepository()


async def test_generate_uses_task_context_and_persists(repo):
    llm = FakeLlmClient(reply="Focus on A")
    reader = FakeTaskRead([TaskBrief("A", "pending"), TaskBrief("B", "completed")])
    cmd = GenerateTaskSuggestionCommand(repo, llm, reader, "model-x")
    out = await cmd.execute(GenerateSuggestionInput(owner_id=uuid4()))
    assert out.status == "completed"
    assert out.response == "Focus on A"
    # prompt included the current tasks
    assert "A" in llm.calls[0] and "B" in llm.calls[0]
    assert len(await repo.list()) == 1


async def test_generate_with_no_tasks(repo):
    llm = FakeLlmClient()
    cmd = GenerateTaskSuggestionCommand(repo, llm, FakeTaskRead([]), "model-x")
    out = await cmd.execute(GenerateSuggestionInput(owner_id=uuid4()))
    assert "no current tasks" in llm.calls[0]
    assert out.status == "completed"


async def test_generate_failure_returns_failed_suggestion(repo):
    llm = FakeLlmClient(fail=True)
    cmd = GenerateTaskSuggestionCommand(repo, llm, FakeTaskRead([]), "model-x")
    out = await cmd.execute(GenerateSuggestionInput(owner_id=uuid4()))
    assert out.status == "failed"
    assert out.error == "LLM unavailable"
    stored = await repo.list()
    assert stored[0].status.value == "failed"


async def test_list_suggestions(repo):
    llm = FakeLlmClient()
    cmd = GenerateTaskSuggestionCommand(repo, llm, FakeTaskRead([]), "model-x")
    await cmd.execute(GenerateSuggestionInput(owner_id=uuid4()))
    listed = await ListSuggestionsQuery(repo).execute()
    assert listed.total == 1 and len(listed.items) == 1
