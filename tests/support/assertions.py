from __future__ import annotations

import ast
from pathlib import Path


def assert_single_audit_event(audit_port, *, event_name: str | None = None) -> dict:
    assert len(audit_port.events) == 1
    event = audit_port.events[0]
    if event_name is not None:
        assert event["event_name"] == event_name
    return event


def assert_outbound_enqueued_once(outbound_port, *, event_type: str) -> object:
    assert len(outbound_port.events) == 1
    event = outbound_port.events[0]
    assert getattr(event, "event_type", None) == event_type
    return event


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    results: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                results.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            results.add(node.module)
    return results


def assert_no_import_prefixes(path: Path, forbidden_prefixes: tuple[str, ...]) -> None:
    imports = imported_modules(path)
    for imported in imports:
        assert not imported.startswith(forbidden_prefixes), f"{path} imports forbidden module: {imported}"
