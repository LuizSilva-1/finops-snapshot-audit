from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import AwsAccount, User
from app.services.aws_base_credentials import get_base_credentials
from app.services.aws_collector import build_session
from app.services.iam_audit import collect_iam_audit

router = APIRouter(prefix='/iam-audit', tags=['iam-audit'])


@router.get('/{account_id}')
def iam_audit(
    account_id: int,
    access_key_old_days: int = 90,
    access_key_unused_days: int = 45,
    user_inactive_days: int = 90,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = db.query(AwsAccount).filter(AwsAccount.id == account_id).first()
    if account is None:
        raise HTTPException(status_code=404, detail='Conta AWS não encontrada')

    if access_key_old_days < 1 or access_key_unused_days < 1 or user_inactive_days < 1:
        raise HTTPException(status_code=400, detail='Thresholds devem ser maiores que zero')

    try:
        session = build_session(
            role_arn=account.role_arn,
            external_id=account.external_id,
            base_credentials=get_base_credentials(db),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f'Falha ao assumir role: {exc}')

    result = collect_iam_audit(
        session,
        access_key_old_days=access_key_old_days,
        access_key_unused_days=access_key_unused_days,
        user_inactive_days=user_inactive_days,
    )
    result['account'] = {
        'id': account.id,
        'name': account.name,
        'account_id': account.account_id,
    }
    return result
