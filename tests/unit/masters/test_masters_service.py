from __future__ import annotations

import pytest

from service_marketplace.modules.masters.application.dto import SetMasterLifecycleCommand
from service_marketplace.modules.masters.application.service import MastersService
from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus
from service_marketplace.modules.masters.domain.errors import InvalidMasterLifecycleTransitionError
from tests.support.assertions import assert_single_audit_event
from tests.support.builders import build_master_profile_snapshot
from tests.support.fakes import FakeMasterProfileStore, FakeUnitOfWorkFactory, RecordingAuditPort


def build_service(profile):
    audit = RecordingAuditPort()
    service = MastersService(
        profile_store=FakeMasterProfileStore((profile,)),
        audit=audit,
        uow_factory=FakeUnitOfWorkFactory(),
    )
    return service, audit


def test_set_lifecycle_status_sets_offline_and_audits():
    profile = build_master_profile_snapshot(
        lifecycle_status=MasterLifecycleStatus.PENDING_VERIFICATION,
        availability_status=MasterAvailabilityStatus.AVAILABLE,
    )
    service, audit = build_service(profile)

    result = service.set_lifecycle_status(
        SetMasterLifecycleCommand(
            master_profile_id=profile.id,
            target_status=MasterLifecycleStatus.ACTIVE,
            actor_ref="admin-1",
            reason="verified",
        )
    )

    assert result.profile.lifecycle_status is MasterLifecycleStatus.ACTIVE
    assert result.profile.availability_status is MasterAvailabilityStatus.OFFLINE
    event = assert_single_audit_event(audit, event_name="master.lifecycle_changed")
    assert event["payload"]["previous_status"] == MasterLifecycleStatus.PENDING_VERIFICATION.value
    assert event["payload"]["target_status"] == MasterLifecycleStatus.ACTIVE.value


def test_invalid_transition_raises():
    profile = build_master_profile_snapshot(lifecycle_status=MasterLifecycleStatus.ACTIVE)
    service, audit = build_service(profile)

    with pytest.raises(InvalidMasterLifecycleTransitionError):
        service.set_lifecycle_status(
            SetMasterLifecycleCommand(
                master_profile_id=profile.id,
                target_status=MasterLifecycleStatus.PENDING_VERIFICATION,
                actor_ref="admin-1",
            )
        )

    assert audit.events == []
