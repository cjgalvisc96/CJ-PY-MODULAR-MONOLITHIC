"""UsersContainer — wires the users context's use cases, repository, and Keycloak auth."""

from dependency_injector import containers, providers

from todo_app.contexts.users.application.commands.change_user_role import (
    ChangeUserRoleCommand,
)
from todo_app.contexts.users.application.commands.register_user import RegisterUserCommand
from todo_app.contexts.users.application.queries.get_user import GetUserByIdQuery
from todo_app.contexts.users.application.queries.list_users import ListUsersQuery
from todo_app.contexts.users.domain.services.email_uniqueness import EmailUniquenessChecker
from todo_app.contexts.users.infrastructure.auth.keycloak import KeycloakAuthenticator
from todo_app.contexts.users.infrastructure.db.repositories.sqlalchemy_user_repository import (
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

    authenticator = providers.Singleton(
        KeycloakAuthenticator,
        server_url=config.keycloak_url,
        realm=config.keycloak_realm,
        client_id=config.keycloak_client_id,
        issuer=config.keycloak_issuer,
    )
