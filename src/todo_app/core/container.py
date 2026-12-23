"""ApplicationContainer — the composition root.

Contexts never import each other: one that needs another receives the provider's
implementation of its contract (``contexts/shared/contracts``) here.
"""

from dependency_injector import containers, providers

from todo_app.contexts.ai.container import AiContainer
from todo_app.contexts.shared.container import SharedContainer
from todo_app.contexts.tasks.container import TasksContainer
from todo_app.contexts.users.container import UsersContainer
from todo_app.core.config import Settings, get_settings


class ApplicationContainer(containers.DeclarativeContainer):
    config = providers.Configuration()

    shared = providers.Container(SharedContainer, config=config)
    users = providers.Container(UsersContainer, config=config, shared=shared)
    tasks = providers.Container(TasksContainer, shared=shared, user_service=users.user_service)
    ai = providers.Container(AiContainer, config=config, task_service=tasks.task_service)


def build_container(settings: Settings | None = None) -> ApplicationContainer:
    container = ApplicationContainer()
    container.config.from_dict((settings or get_settings()).as_provider_dict())
    return container
