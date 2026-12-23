"""Write use cases: one class per command, each with a single ``execute``."""

import logging
from typing import TYPE_CHECKING

from todo_app.contexts.ai.application.dto import GenerateSuggestionInput, SuggestionOutput
from todo_app.contexts.ai.domain.entities import AiSuggestion, ModelIdentifier, PromptText

if TYPE_CHECKING:
    from todo_app.contexts.ai.domain.ports import LlmClient
    from todo_app.contexts.ai.domain.repositories import SuggestionRepository
    from todo_app.contexts.shared.contracts.tasks import TaskService, TaskSummary


logger = logging.getLogger(__name__)


class GenerateTaskSuggestionCommand:
    def __init__(
        self,
        repository: SuggestionRepository,
        llm_client: LlmClient,
        tasks: TaskService,
        model_id: str,
    ) -> None:
        self._repository = repository
        self._llm = llm_client
        self._tasks = tasks
        self._model = ModelIdentifier(model_id)

    async def execute(self, data: GenerateSuggestionInput) -> SuggestionOutput:
        tasks = await self._tasks.list_tasks_for_owner(data.owner_id)
        prompt = PromptText(self._build_prompt(data.instruction, tasks))
        suggestion = AiSuggestion.request(prompt=prompt, model=self._model)
        await self._repository.add(suggestion)
        try:
            completion = await self._llm.complete(prompt, self._model)
            suggestion.complete(completion.text)
        except Exception as exc:
            # Returned, not re-raised: raising would roll back the failure record.
            suggestion.fail(str(exc))
            logger.exception(
                "ai.suggestion_failed", extra={"suggestion_id": str(suggestion.id.value)}
            )
        else:
            logger.info(
                "ai.suggestion_generated", extra={"suggestion_id": str(suggestion.id.value)}
            )
        await self._repository.update(suggestion)
        return SuggestionOutput.from_entity(suggestion)

    @staticmethod
    def _build_prompt(instruction: str, tasks: list[TaskSummary]) -> str:
        if tasks:
            listing = "\n".join(f"- [{task.status}] {task.title}" for task in tasks)
        else:
            listing = "(no current tasks)"
        return (
            f"{instruction}\n\nThe user's current tasks are:\n{listing}\n\n"
            "Respond with a single concise, actionable suggestion."
        )
