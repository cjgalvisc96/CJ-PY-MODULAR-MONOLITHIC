"""Wires the users context — the one place that knows which adapter backs each port."""

from dependency_injector import containers, providers

from todo_app.contexts.users.application.commands import (
    ChangeUserRoleCommand,
    RegisterUserCommand,
)
from todo_app.contexts.users.application.queries import GetUserByIdQuery, ListUsersQuery
from todo_app.contexts.users.application.service import UserContractService
from todo_app.contexts.users.domain.services import EmailUniquenessChecker
from todo_app.contexts.users.infrastructure.keycloak import KeycloakAuthenticator
from todo_app.contexts.users.infrastructure.repositories import (
    SqlAlchemyUserRepository,
)


class UsersContainer(containers.DeclarativeContainer):
    config = providers.Configuration()
    shared = providers.DependenciesContainer()

    user_repository = providers.Factory(SqlAlchemyUserRepository)

    email_uniqueness = providers.Factory(EmailUniquenessChecker, repository=user_repository)

    register_user_command = providers.Factory(
        RegisterUserCommand,
        repository=user_repository,
        uniqueness=email_uniqueness,
        publisher=shared.event_publisher,
    )
    change_user_role_command = providers.Factory(ChangeUserRoleCommand, repository=user_repository)

    get_user_query = providers.Factory(GetUserByIdQuery, repository=user_repository)
    list_users_query = providers.Factory(ListUsersQuery, repository=user_repository)

    # What the API receives to know who is calling: the contract (``AuthService``).
    auth_service = providers.Singleton(
        KeycloakAuthenticator,
        server_url=config.keycloak_url,
        realm=config.keycloak_realm,
        client_id=config.keycloak_client_id,
        issuer=config.keycloak_issuer,
    )

    # What other contexts receive: the contract, never this context's internals.
    user_service = providers.Factory(UserContractService, repository=user_repository)
