"""Public audit query contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.modules.audit.queries.dto import AuditTimelineQuery, AuditTimelineResult


class AuditTimelinePublicQuery(Protocol):
    def query_timeline(self, query: AuditTimelineQuery) -> AuditTimelineResult:
        ...
