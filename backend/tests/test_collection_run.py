from datetime import datetime

from app.models import AwsAccount, FinopsFinding
from app.routers import collection
from app.schemas import CollectionRequest


class DummySession:
    pass


def test_collection_run_creates_diff_and_findings(db_session, user, monkeypatch):
    calls = {"ec2": 0}

    def fake_build_session(role_arn, external_id, base_credentials=None):
        return DummySession()

    def fake_collect_ec2(session, account_id, regions):
        calls["ec2"] += 1
        if calls["ec2"] == 1:
            return [
                {
                    "service": "ec2",
                    "account_id": account_id,
                    "region": "us-east-1",
                    "resource_id": "i-1",
                    "resource_name": "app-1",
                    "resource_type": "t3.micro",
                    "state": "running",
                    "owner_tag": "team-a",
                    "cost_center_tag": "cc-100",
                    "created_at_aws": datetime.utcnow().isoformat(),
                    "fingerprint": "fp-a",
                },
                {
                    "service": "ec2",
                    "account_id": account_id,
                    "region": "us-east-1",
                    "resource_id": "i-2",
                    "resource_name": "app-2",
                    "resource_type": "t3.small",
                    "state": "stopped",
                    "owner_tag": None,
                    "cost_center_tag": None,
                    "created_at_aws": datetime.utcnow().isoformat(),
                    "fingerprint": "fp-b",
                },
            ]
        return [
            {
                "service": "ec2",
                "account_id": account_id,
                "region": "us-east-1",
                "resource_id": "i-1",
                "resource_name": "app-1",
                "resource_type": "t3.medium",
                "state": "running",
                "owner_tag": "team-a",
                "cost_center_tag": "cc-100",
                "created_at_aws": datetime.utcnow().isoformat(),
                "fingerprint": "fp-a-changed",
            },
            {
                "service": "ec2",
                "account_id": account_id,
                "region": "us-east-1",
                "resource_id": "i-3",
                "resource_name": "app-3",
                "resource_type": "t3.micro",
                "state": "running",
                "owner_tag": "team-c",
                "cost_center_tag": "cc-300",
                "created_at_aws": datetime.utcnow().isoformat(),
                "fingerprint": "fp-c",
            },
        ]

    monkeypatch.setattr(collection, "build_session", fake_build_session)
    monkeypatch.setattr(collection, "collect_ec2", fake_collect_ec2)
    monkeypatch.setattr(collection, "collect_rds", lambda *args, **kwargs: [])
    monkeypatch.setattr(collection, "lookup_creator", lambda *args, **kwargs: (None, None))

    account = AwsAccount(
        name="Conta X",
        account_id="123456789012",
        role_arn="arn:aws:iam::123456789012:role/FinOps",
        default_region="us-east-1",
        integration_status="ok",
        created_by=user.id,
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    first = collection.run_collection(
        CollectionRequest(aws_account_id=account.id, services=["ec2"], regions=["us-east-1"], include_audit=False),
        user,
        db_session,
    )
    first_summary = first["summary"][0]
    assert first_summary["total"] == 2
    assert first_summary["new"] == 2
    assert first_summary["removed"] == 0
    assert first_summary["changed"] == 0

    second = collection.run_collection(
        CollectionRequest(aws_account_id=account.id, services=["ec2"], regions=["us-east-1"], include_audit=False),
        user,
        db_session,
    )
    second_summary = second["summary"][0]
    assert second_summary["total"] == 2
    assert second_summary["new"] == 1
    assert second_summary["removed"] == 1
    assert second_summary["changed"] == 1

    finding_types = [row.finding_type for row in db_session.query(FinopsFinding).all()]
    assert "new_resource" in finding_types
    assert "config_change" in finding_types
    assert "missing_tag" in finding_types
    assert "stopped_instance" in finding_types

    config_change = db_session.query(FinopsFinding).filter(FinopsFinding.finding_type == "config_change").first()
    assert config_change is not None
    assert "Mudanças detectadas:" in config_change.description
    assert "resource_type:" in config_change.description


def test_collection_run_blocks_when_same_service_is_running(db_session, user, monkeypatch):
    def fake_build_session(role_arn, external_id, base_credentials=None):
        return DummySession()

    monkeypatch.setattr(collection, "build_session", fake_build_session)

    account = AwsAccount(
        name="Conta Y",
        account_id="999999999999",
        role_arn="arn:aws:iam::999999999999:role/FinOps",
        default_region="us-east-1",
        integration_status="ok",
        created_by=user.id,
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    from app.models import SnapshotRun

    db_session.add(SnapshotRun(aws_account_id=account.id, service="ec2", status="running"))
    db_session.commit()

    import pytest
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        collection.run_collection(
            CollectionRequest(aws_account_id=account.id, services=["ec2"], regions=["us-east-1"], include_audit=False),
            user,
            db_session,
        )

    assert exc.value.status_code == 409
    assert "coleta em andamento" in str(exc.value.detail).lower()
