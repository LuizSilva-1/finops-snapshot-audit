from datetime import datetime, timezone

from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import AwsAccount, User
from app.schemas import AwsAccountCreate, AwsAccountOut, AwsBaseCredentialsIn, AwsBaseCredentialsStatusOut
from app.services.aws_base_credentials import credentials_status, get_base_credentials, set_base_credentials
from app.services.aws_collector import build_session

router = APIRouter(prefix='/aws-accounts', tags=['aws-accounts'])


def _integration_error_status(exc: Exception) -> str:
    if isinstance(exc, NoCredentialsError):
        return 'error: sem-cred-base'
    return f'error: {exc.__class__.__name__}'


@router.get('', response_model=list[AwsAccountOut])
def list_accounts(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(AwsAccount).order_by(AwsAccount.name.asc()).all()


@router.get('/base-credentials/status', response_model=AwsBaseCredentialsStatusOut)
def base_credentials_status(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    configured, updated_at = credentials_status(db)
    return AwsBaseCredentialsStatusOut(configured=configured, updated_at=updated_at)


@router.post('/base-credentials')
def save_base_credentials(payload: AwsBaseCredentialsIn, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = set_base_credentials(
        db,
        access_key_id=payload.access_key_id,
        secret_access_key=payload.secret_access_key,
        session_token=payload.session_token,
    )
    return {'ok': True, 'updated_at': row.updated_at}


@router.post('', response_model=AwsAccountOut)
def create_account(payload: AwsAccountCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exists = db.query(AwsAccount).filter(AwsAccount.account_id == payload.account_id.strip()).first()
    if exists:
        raise HTTPException(status_code=409, detail='Conta já cadastrada')

    account = AwsAccount(
        name=payload.name.strip(),
        account_id=payload.account_id.strip(),
        role_arn=payload.role_arn.strip(),
        external_id=(payload.external_id or '').strip() or None,
        default_region=payload.default_region.strip(),
        created_by=user.id,
        integration_status='pending',
    )

    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@router.post('/{account_id}/test')
def test_account(account_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.query(AwsAccount).filter(AwsAccount.id == account_id).first()
    if account is None:
        raise HTTPException(status_code=404, detail='Conta não encontrada')

    try:
        session = build_session(
            role_arn=account.role_arn,
            external_id=account.external_id,
            base_credentials=get_base_credentials(db),
        )
        identity = session.client('sts').get_caller_identity()
        account.integration_status = 'ok'
        account.last_collection_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        return {'ok': True, 'identity': identity}
    except Exception as exc:
        account.integration_status = _integration_error_status(exc)
        db.commit()
        return {'ok': False, 'error': str(exc)}
