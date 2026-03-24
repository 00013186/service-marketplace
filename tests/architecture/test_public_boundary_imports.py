from __future__ import annotations

from pathlib import Path

from tests.support.assertions import imported_modules
from tests.support.builders import repo_root


MODULES_ROOT = repo_root() / "src" / "service_marketplace" / "modules"


def _python_files() -> list[Path]:
    return sorted(path for path in MODULES_ROOT.rglob("*.py") if path.name != "__init__.py")


def test_cross_module_imports_avoid_forbidden_layers() -> None:
    for path in _python_files():
        current_module = path.relative_to(MODULES_ROOT).parts[0]
        for imported in imported_modules(path):
            if not imported.startswith("service_marketplace.modules."):
                continue
            target_module = imported.split(".")[2]
            if target_module == current_module:
                continue
            assert ".persistence" not in imported, f"{path} imports foreign persistence layer: {imported}"
            assert ".domain" not in imported, f"{path} imports foreign domain layer: {imported}"
            assert ".transport" not in imported, f"{path} imports foreign transport layer: {imported}"
            assert not imported.endswith(".models"), f"{path} imports foreign ORM models: {imported}"
