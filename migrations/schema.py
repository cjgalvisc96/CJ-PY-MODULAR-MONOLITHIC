"""Print the DDL of every SQLAlchemy model — the desired schema `task atlas:diff` compares against."""

from atlas_provider_sqlalchemy.ddl import print_ddl

from todo_app.contexts.shared.infrastructure.database import Base
from todo_app.core import container  # noqa: F401 — importing it registers every model

print_ddl("postgresql", [Base])
