from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import FinopsFinding, User
from app.schemas import FindingOut

router = APIRouter(prefix='/findings', tags=['findings'])


@router.get('', response_model=list[FindingOut])
def list_findings(
    status: str | None = 'open',
    service: str | None = None,
    severity: str | None = None,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FinopsFinding)
    if status:
        query = query.filter(FinopsFinding.status == status)
    if service:
        query = query.filter(FinopsFinding.service == service)
    if severity:
        query = query.filter(FinopsFinding.severity == severity)
    return query.order_by(FinopsFinding.created_at.desc()).limit(300).all()
