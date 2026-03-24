from __future__ import annotations

from pathlib import Path

from tests.support.assertions import assert_no_import_prefixes
from tests.support.builders import repo_root


TRANSPORT_FILES = (
    repo_root() / "src" / "service_marketplace" / "modules" / "telegram_gateway" / "transport" / "client_handlers.py",
    repo_root() / "src" / "service_marketplace" / "modules" / "telegram_gateway" / "transport" / "master_handlers.py",
    repo_root() / "src" / "service_marketplace" / "modules" / "telegram_gateway" / "transport" / "router.py",
    repo_root() / "src" / "service_marketplace" / "modules" / "telegram_gateway" / "transport" / "webhook.py",
)


def test_transport_files_only_depend_on_telegram_gateway_layers() -> None:
    forbidden_prefixes = (
        "service_marketplace.modules.orders",
        "service_marketplace.modules.dispatch",
        "service_marketplace.modules.penalties",
        "service_marketplace.modules.reviews",
        "service_marketplace.modules.masters",
        "service_marketplace.modules.admin",
        "service_marketplace.modules.notifications",
        "service_marketplace.modules.audit",
        "service_marketplace.modules.reliability",
    )
    for path in TRANSPORT_FILES:
        assert_no_import_prefixes(path, forbidden_prefixes)
