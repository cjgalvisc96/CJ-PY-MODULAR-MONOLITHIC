"""Wires the ai context — the one place that knows which adapter backs each port."""

from dependency_injector import containers, providers

from todo_app.contexts.ai.application.commands import (
    GenerateTaskSuggestionCommand,
)
from todo_app.contexts.ai.application.queries import ListSuggestionsQuery
from todo_app.contexts.ai.domain.ports import LlmClient
from todo_app.contexts.ai.infrastructure.llm import BedrockLlmClient, StubLlmClient
from todo_app.contexts.ai.infrastructure.repositories import (
    SqlAlchemySuggestionRepository,
)


def _build_llm_client(debug: bool, region: str) -> LlmClient:
    if debug:
        return StubLlmClient()
    return BedrockLlmClient(region=region)


class AiContainer(containers.DeclarativeContainer):
    config = providers.Configuration()

    task_service = providers.Dependency()  # the tasks contract, passed in by the root

    suggestion_repository = providers.Factory(SqlAlchemySuggestionRepository)

    llm_client = providers.Singleton(
        _build_llm_client, debug=config.debug, region=config.aws_region
    )

    generate_suggestion_command = providers.Factory(
        GenerateTaskSuggestionCommand,
        repository=suggestion_repository,
        llm_client=llm_client,
        tasks=task_service,
        model_id=config.bedrock_model_id,
    )

    list_suggestions_query = providers.Factory(
        ListSuggestionsQuery, repository=suggestion_repository
    )
