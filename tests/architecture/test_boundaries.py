"""Architecture boundary tests — runs import-linter contracts from pyproject.toml.

Asserts layer direction (domain ← application ← infrastructure), domain
framework-purity, and the presentation→infrastructure ban.
"""

import ast
import subprocess
import sys
from pathlib import Path

import pytest


def test_import_linter_contracts_pass():
    result = subprocess.run(
        [sys.executable, "-m", "importlinter.cli", "lint"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        pytest.fail("import-linter contracts failed:\n" + result.stdout + "\n" + result.stderr)


def test_contexts_only_talk_through_shared_contracts():
    """No context imports another one — whatever contexts exist, with no list to maintain.

    The only thing a context may import from outside itself is ``contexts.shared``,
    where the contracts between contexts live.
    """
    contexts = Path("src/todo_app/contexts")
    prefix = "todo_app.contexts."
    offenders = []
    for path in contexts.rglob("*.py"):
        owner = path.relative_to(contexts).parts[0]
        for node in ast.walk(ast.parse(path.read_text())):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            names += [alias.name for alias in node.names] if isinstance(node, ast.Import) else []
            for name in names:
                if not name.startswith(prefix):
                    continue
                target = name.removeprefix(prefix).split(".")[0]
                if target not in {owner, "shared"}:
                    offenders.append(f"{path}: imports {name}")
    assert not offenders, "contexts must use contexts/shared/contracts:\n" + "\n".join(offenders)
