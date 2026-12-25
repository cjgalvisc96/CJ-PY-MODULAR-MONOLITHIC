"""Domain errors shared by every bounded context."""


class DomainError(Exception):
    """Base of every error the domain raises."""


class DomainValidationError(DomainError):
    """A value object or entity invariant was violated."""


class EntityNotFoundError(DomainError):
    def __init__(self, entity: str, identifier: object) -> None:
        self.entity = entity
        self.identifier = identifier
        super().__init__(f"{entity} not found: {identifier}")


class ConflictError(DomainError):
    """An operation conflicts with an existing aggregate (e.g. uniqueness)."""


class PermissionDeniedError(DomainError):
    """The caller is known, but may not do this."""


class AuthenticationError(DomainError):
    """The caller did not prove who they are."""
