from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import AwsAccount, FinopsFinding, ResourceSnapshot, SnapshotRun, User

router = APIRouter(prefix='/dashboard', tags=['dashboard'])


@router.get('/summary')
def summary(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_accounts = db.query(func.count(AwsAccount.id)).scalar() or 0
    total_resources = db.query(func.count(ResourceSnapshot.id)).scalar() or 0

    latest_runs = db.query(SnapshotRun).order_by(SnapshotRun.finished_at.desc()).limit(20).all()
    changes = sum((r.changed_count or 0) for r in latest_runs)
    new_resources = sum((r.new_count or 0) for r in latest_runs)
    removed_resources = sum((r.removed_count or 0) for r in latest_runs)

    stopped_count = (
        db.query(func.count(FinopsFinding.id))
        .filter(FinopsFinding.finding_type == 'stopped_instance', FinopsFinding.status == 'open')
        .scalar()
        or 0
    )
    waste_alerts = (
        db.query(func.count(FinopsFinding.id))
        .filter(FinopsFinding.status == 'open')
        .scalar()
        or 0
    )

    last_collection = db.query(func.max(SnapshotRun.finished_at)).scalar()

    return {
        'total_accounts': total_accounts,
        'total_resources': total_resources,
        'changes_detected': changes,
        'new_resources_detected': new_resources,
        'removed_resources_detected': removed_resources,
        'potentially_idle_resources': stopped_count,
        'waste_alerts': waste_alerts,
        'last_collection_at': last_collection,
    }
