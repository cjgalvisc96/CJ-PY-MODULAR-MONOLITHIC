"""The instructions agents follow must match the project: every task, link and skill exists."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCUMENTS = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    *sorted((ROOT / "docs").rglob("*.md")),
    *sorted((ROOT / ".harness").rglob("*.md")),
]
TASKS = set(re.findall(r"^  ([\w:-]+):$", (ROOT / "Taskfile.yml").read_text(), re.MULTILINE))


# Tasks of the platform repository (local-gitops), which the operations pages also describe.
PLATFORM_TASKS = {"install", "eks:register-app"}


def _name(document: Path) -> str:
    return str(document.relative_to(ROOT))


@pytest.mark.parametrize("document", DOCUMENTS, ids=_name)
def test_every_task_named_in_the_documents_exists(document):
    text = document.read_text()
    # `task name` in inline code, and "task name" starting a line of a code block
    named = set(re.findall(r"(?:`|^)task ([\w-]+(?::[\w-]+)*)", text, re.MULTILINE))
    missing = named - TASKS - PLATFORM_TASKS
    assert not missing, f"no such task: {sorted(missing)}"


@pytest.mark.parametrize("document", DOCUMENTS, ids=_name)
def test_every_relative_link_resolves(document):
    links = re.findall(r"\]\((?!https?://|#|mailto:)([^)#\s]+)", document.read_text())
    broken = [link for link in links if not (document.parent / link).exists()]
    assert not broken


def test_every_skill_and_agent_is_named_after_its_file():
    skills = {path.parent.name: path for path in (ROOT / ".harness/skills").glob("*/SKILL.md")}
    agents = {path.stem: path for path in (ROOT / ".harness/agents").glob("*.md")}
    assert skills
    assert agents
    for name, path in (skills | agents).items():
        header = path.read_text().split("---")[1]
        assert f"\nname: {name}\n" in header
        assert "\ndescription:" in header


def test_tool_specific_files_link_to_the_harness():
    links = [ROOT / "CLAUDE.md", *(p for p in (ROOT / ".claude").iterdir() if p.is_symlink())]
    assert len(links) > 1
    assert all(link.exists() for link in links), "dangling symlink"
