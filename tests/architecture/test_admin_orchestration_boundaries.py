from __future__ import annotations

from tests.support.assertions import imported_modules
from tests.support.builders import repo_root


ADMIN_SERVICE = repo_root() / "src" / "service_marketplace" / "modules" / "admin" / "application" / "service.py"


def test_admin_service_avoids_persistence_domain_and_transport_imports() -> None:
    imports = imported_modules(ADMIN_SERVICE)
    for imported in imports:
        assert ".persistence" not in imported, f"Admin service imports persistence directly: {imported}"
        assert ".domain" not in imported, f"Admin service imports domain directly: {imported}"
        assert ".transport" not in imported, f"Admin service imports transport directly: {imported}"
        assert not imported.endswith(".models"), f"Admin service imports ORM models directly: {imported}"


def test_admin_service_depends_on_public_services_and_query_contracts() -> None:
    imports = imported_modules(ADMIN_SERVICE)
    assert "service_marketplace.modules.dispatch.public" in imports
    assert "service_marketplace.modules.admin.application.ports" in imports
