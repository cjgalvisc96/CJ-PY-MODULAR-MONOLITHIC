import logging

import pytest
from pydantic import ValidationError

from todo_app.contexts.tasks.application.commands import CreateTaskCommand
from todo_app.contexts.tasks.application.service import TaskContractService
from todo_app.contexts.users.application.service import UserContractService
from todo_app.core.config import Settings, get_settings
from todo_app.core.container import build_container
from todo_app.core.logging import configure_logging


def test_configure_logging_sets_level_and_emits_json(capsys):
    configure_logging("WARNING")
    assert logging.getLogger().level == logging.WARNING
    try:
        raise ValueError("boom")
    except ValueError:
        logging.getLogger("test").exception("failed", extra={"task_id": "42"})
    line = capsys.readouterr().err
    assert '"message": "failed"' in line
    assert '"task_id": "42"' in line
    assert "ValueError: boom" in line
    configure_logging("not-a-level")  # falls back to INFO
    assert logging.getLogger().level == logging.INFO


def test_settings_derive_dsn_and_cors_origins():
    settings = Settings(
        db_user="u",
        db_password="p@ss",  # escaped in the DSN
        db_host="h",
        db_port=1,
        db_name="d",
        cors_allow_origins="http://a, http://b",
    )
    assert settings.database_dsn == "postgresql+asyncpg://u:p%40ss@h:1/d"
    assert Settings(redis_password="r/d").redis_dsn == "redis://:r%2Fd@localhost:6379/0"
    assert settings.cors_origin_list == ["http://a", "http://b"]
    assert settings.as_provider_dict()["database_dsn"] == settings.database_dsn


def test_get_settings_is_cached_and_feeds_the_container():
    settings = get_settings()
    assert get_settings() is settings
    container = build_container()
    assert container.config.app_name() == settings.app_name


def test_owner_names_the_environment():
    assert Settings(owner="prod", db_password="s3cret").owner == "prod"
    with pytest.raises(ValidationError):
        Settings(owner="staging")  # type: ignore[arg-type]


@pytest.mark.parametrize("owner", ["dev", "prod"])
def test_only_the_local_environment_accepts_the_development_password(owner):
    with pytest.raises(ValidationError, match="DB_PASSWORD"):
        Settings(owner=owner, db_password="changeme")
    assert Settings(owner="local", db_password="changeme").owner == "local"


def test_contexts_receive_each_other_through_contracts():
    container = build_container()
    create_task = container.tasks.create_task_command()
    assert isinstance(create_task, CreateTaskCommand)
    assert isinstance(create_task._users, UserContractService)
    assert isinstance(container.ai.generate_suggestion_command()._tasks, TaskContractService)
    assert container.shared.database() is container.shared.database()  # singleton
