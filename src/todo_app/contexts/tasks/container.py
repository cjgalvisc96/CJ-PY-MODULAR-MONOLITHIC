"""Wires the tasks context — the one place that knows which adapter backs each port."""

from dependency_injector import containers, providers

from todo_app.contexts.tasks.application.commands import (
    CompleteTaskCommand,
    CreateTaskCommand,
    UpdateTaskCommand,
)
from todo_app.contexts.tasks.application.queries import GetTaskQuery, ListTasksQuery
from todo_app.contexts.tasks.application.service import TaskContractService
from todo_app.contexts.tasks.infrastructure.repositories import (
    SqlAlchemyTaskRepository,
)


class TasksContainer(containers.DeclarativeContainer):
    shared = providers.DependenciesContainer()

    user_service = providers.Dependency()  # the users contract, passed in by the root

    task_repository = providers.Factory(SqlAlchemyTaskRepository)

    create_task_command = providers.Factory(
        CreateTaskCommand,
        repository=task_repository,
        users=user_service,
        publisher=shared.event_publisher,
    )
    complete_task_command = providers.Factory(
        CompleteTaskCommand,
        repository=task_repository,
        publisher=shared.event_publisher,
    )
    update_task_command = providers.Factory(UpdateTaskCommand, repository=task_repository)

    get_task_query = providers.Factory(GetTaskQuery, repository=task_repository)
    list_tasks_query = providers.Factory(ListTasksQuery, repository=task_repository)

    # What other contexts receive: the contract, never this context's internals.
    task_service = providers.Factory(TaskContractService, repository=task_repository)
