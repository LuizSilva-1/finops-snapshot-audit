from datetime import datetime

from app.models import AwsAccount, FinopsFinding, ResourceSnapshot, SnapshotRun
from app.routers import dashboard, findings


def test_dashboard_summary_and_findings_filters(db_session, user):
    account = AwsAccount(
        name="Conta Teste",
        account_id="123456789012",
        role_arn="arn:aws:iam::123456789012:role/FinOps",
        default_region="us-east-1",
        integration_status="ok",
    )
    db_session.add(account)
    db_session.flush()

    run = SnapshotRun(
        aws_account_id=account.id,
        service="ec2",
        status="success",
        finished_at=datetime.utcnow(),
        total_resources=2,
        new_count=1,
        removed_count=1,
        changed_count=1,
    )
    db_session.add(run)
    db_session.flush()

    db_session.add_all(
        [
            ResourceSnapshot(
                run_id=run.id,
                aws_account_id=account.id,
                service="ec2",
                resource_id="i-1",
                resource_name="app-1",
                region="us-east-1",
                resource_type="t3.micro",
                state="running",
                fingerprint="fp1",
                payload_json="{}",
            ),
            ResourceSnapshot(
                run_id=run.id,
                aws_account_id=account.id,
                service="ec2",
                resource_id="i-2",
                resource_name="app-2",
                region="us-east-1",
                resource_type="t3.small",
                state="stopped",
                fingerprint="fp2",
                payload_json="{}",
            ),
        ]
    )

    db_session.add_all(
        [
            FinopsFinding(
                run_id=run.id,
                aws_account_id=account.id,
                finding_type="stopped_instance",
                severity="medium",
                title="Stopped EC2",
                description="instancia parada",
                service="ec2",
                resource_id="i-2",
                region="us-east-1",
                status="open",
            ),
            FinopsFinding(
                run_id=run.id,
                aws_account_id=account.id,
                finding_type="missing_tag",
                severity="high",
                title="Sem tags",
                description="faltando owner",
                service="rds",
                resource_id="db-1",
                region="us-east-1",
                status="open",
            ),
            FinopsFinding(
                run_id=run.id,
                aws_account_id=account.id,
                finding_type="old_closed",
                severity="low",
                title="closed",
                description="closed",
                service="ec2",
                resource_id="i-3",
                region="us-east-1",
                status="closed",
            ),
        ]
    )
    db_session.commit()

    summary = dashboard.summary(user, db_session)
    assert summary["total_accounts"] == 1
    assert summary["total_resources"] == 2
    assert summary["changes_detected"] == 1
    assert summary["new_resources_detected"] == 1
    assert summary["removed_resources_detected"] == 1
    assert summary["potentially_idle_resources"] == 1
    assert summary["waste_alerts"] == 2

    filtered = findings.list_findings(status="open", service="rds", severity="high", _=user, db=db_session)
    assert len(filtered) == 1
    assert filtered[0].finding_type == "missing_tag"
