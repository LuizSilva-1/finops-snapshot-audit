from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import AwsBaseCredential
from app.security import decrypt_secret, encrypt_secret


def set_base_credentials(db: Session, *, access_key_id: str, secret_access_key: str, session_token: str | None) -> AwsBaseCredential:
    row = db.query(AwsBaseCredential).filter(AwsBaseCredential.id == 1).first()
    if row is None:
        row = AwsBaseCredential(id=1, access_key_id_enc='', secret_access_key_enc='')
        db.add(row)

    row.access_key_id_enc = encrypt_secret(access_key_id.strip())
    row.secret_access_key_enc = encrypt_secret(secret_access_key.strip())
    row.session_token_enc = encrypt_secret(session_token.strip()) if session_token and session_token.strip() else None
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(row)
    return row


def get_base_credentials(db: Session) -> dict[str, str] | None:
    row = db.query(AwsBaseCredential).filter(AwsBaseCredential.id == 1).first()
    if row is None:
        return None

    access_key_id = decrypt_secret(row.access_key_id_enc)
    secret_access_key = decrypt_secret(row.secret_access_key_enc)
    if not access_key_id or not secret_access_key:
        return None

    result = {
        'aws_access_key_id': access_key_id,
        'aws_secret_access_key': secret_access_key,
    }
    session_token = decrypt_secret(row.session_token_enc) if row.session_token_enc else ''
    if session_token:
        result['aws_session_token'] = session_token
    return result


def credentials_status(db: Session) -> tuple[bool, datetime | None]:
    row = db.query(AwsBaseCredential).filter(AwsBaseCredential.id == 1).first()
    return (row is not None, row.updated_at if row else None)
