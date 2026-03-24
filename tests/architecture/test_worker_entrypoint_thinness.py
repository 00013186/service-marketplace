from __future__ import annotations

from tests.support.assertions import imported_modules
from tests.support.builders import repo_root


TASK_FILES = (
    repo_root() / "src" / "service_marketplace" / "jobs" / "outbound_tasks.py",
    repo_root() / "src" / "service_marketplace" / "jobs" / "inactivity_tasks.py",
    repo_root() / "src" / "service_marketplace" / "jobs" / "offer_expiry_tasks.py",
)


def test_worker_entrypoints_do_not_import_persistence_or_domain_layers() -> None:
    for path in TASK_FILES:
        imports = imported_modules(path)
        assert "sqlalchemy" not in imports
        for imported in imports:
            assert ".persistence" not in imported, f"{path} imports persistence directly: {imported}"
            assert ".domain" not in imported, f"{path} imports domain logic directly: {imported}"


def test_worker_entrypoints_delegate_through_wiring() -> None:
    for path in TASK_FILES:
        imports = imported_modules(path)
        assert "service_marketplace.app.wiring" in imports
