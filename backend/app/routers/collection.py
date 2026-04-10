from __future__ import annotations

import json
from datetime import datetime, timezone

from botocore.exceptions import NoCredentialsError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models import AwsAccount, FinopsFinding, ResourceSnapshot, SnapshotRun, User
from app.schemas import CollectionRequest
from app.services.aws_base_credentials import get_base_credentials
from app.services.aws_collector import build_session, collect_ec2, collect_rds, lookup_creator
from app.services.diff_engine import compare_snapshots

router = APIRouter(prefix='/collection', tags=['collection'])


def _change_details(service: str, before: dict, after: dict) -> str:
    # Campos relevantes para investigação por serviço.
    tracked_common = ['resource_name', 'region', 'resource_type', 'state', 'owner_tag', 'cost_center_tag']
    tracked_rds = ['engine', 'engine_version', 'allocated_storage', 'storage_type', 'multi_az']
    tracked_ec2 = ['resource_type', 'state']
    tracked = tracked_common + (tracked_rds if service == 'rds' else tracked_ec2 if service == 'ec2' else [])

    def pick(item: dict, field: str):
        if field in item:
            return item.get(field)
        payload = item.get('payload')
        if isinstance(payload, dict):
            return payload.get(field)
        return None

    changes: list[str] = []
    seen: set[str] = set()
    for field in tracked:
        if field in seen:
            continue
        seen.add(field)
        old = pick(before, field)
        new = pick(after, field)
        if old != new:
            changes.append(f'{field}: {old if old is not None else "-"} -> {new if new is not None else "-"}')

    if not changes:
        return 'Mudanças detectadas no fingerprint, sem detalhe de campo rastreável.'
    return 'Mudanças detectadas: ' + '; '.join(changes[:8])


def _save_resources(db: Session, *, run: SnapshotRun, resources: list[dict], include_audit: bool, session) -> None:
    for item in resources:
        creator_arn = None
        creator_event_time = None
        if include_audit:
            creator_arn, creator_event_time = lookup_creator(
                session,
                region=item['region'],
                resource_id=item['resource_id'],
            )

        db.add(
            ResourceSnapshot(
                run_id=run.id,
                aws_account_id=run.aws_account_id,
                service=item['service'],
                resource_id=item['resource_id'],
                resource_name=item.get('resource_name'),
                region=item['region'],
                resource_type=item.get('resource_type'),
                state=item.get('state'),
                fingerprint=item['fingerprint'],
                created_at_aws=item.get('created_at_aws'),
                owner_tag=item.get('owner_tag'),
                cost_center_tag=item.get('cost_center_tag'),
                payload_json=json.dumps(item, ensure_ascii=False, default=str),
                creator_arn=creator_arn,
                creator_event_time=creator_event_time,
            )
        )


def _add_finding(db: Session, *, run: SnapshotRun, ftype: str, severity: str, title: str, description: str, item: dict | None) -> None:
    db.add(
        FinopsFinding(
            run_id=run.id,
            aws_account_id=run.aws_account_id,
            finding_type=ftype,
            severity=severity,
            title=title,
            description=description,
            service=run.service,
            resource_id=item.get('resource_id') if item else None,
            resource_name=item.get('resource_name') if item else None,
            region=item.get('region') if item else None,
        )
    )


@router.post('/run')
def run_collection(payload: CollectionRequest, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.query(AwsAccount).filter(AwsAccount.id == payload.aws_account_id).first()
    if account is None:
        raise HTTPException(status_code=404, detail='Conta AWS não encontrada')

    regions = payload.regions or [account.default_region]
    services = [s.lower() for s in payload.services if s.lower() in {'ec2', 'rds'}]
    if not services:
        raise HTTPException(status_code=400, detail='Serviços válidos: ec2, rds')

    running = (
        db.query(SnapshotRun)
        .filter(
            SnapshotRun.aws_account_id == account.id,
            SnapshotRun.service.in_(services),
            SnapshotRun.status == 'running',
        )
        .all()
    )
    if running:
        in_progress = ', '.join(sorted({row.service for row in running}))
        raise HTTPException(status_code=409, detail=f'Já existe coleta em andamento para: {in_progress}')

    try:
        session = build_session(
            role_arn=account.role_arn,
            external_id=account.external_id,
            base_credentials=get_base_credentials(db),
        )
    except NoCredentialsError as exc:
        account.integration_status = 'error: sem-cred-base'
        db.commit()
        raise HTTPException(status_code=502, detail=f'Falha ao assumir role: {exc}')
    except Exception as exc:
        account.integration_status = f'error: {exc.__class__.__name__}'
        db.commit()
        raise HTTPException(status_code=502, detail=f'Falha ao assumir role: {exc}')

    summary = []
    for service in services:
        run = SnapshotRun(aws_account_id=account.id, service=service, status='running')
        db.add(run)
        db.flush()

        try:
            current_items = collect_ec2(session, account_id=account.account_id, regions=regions) if service == 'ec2' else collect_rds(session, account_id=account.account_id, regions=regions)
            _save_resources(db, run=run, resources=current_items, include_audit=payload.include_audit, session=session)

            prev_run = (
                db.query(SnapshotRun)
                .filter(
                    SnapshotRun.aws_account_id == account.id,
                    SnapshotRun.service == service,
                    SnapshotRun.status == 'success',
                    SnapshotRun.id != run.id,
                )
                .order_by(SnapshotRun.finished_at.desc())
                .first()
            )

            previous_items = []
            if prev_run:
                rows = db.query(ResourceSnapshot).filter(ResourceSnapshot.run_id == prev_run.id).all()
                for row in rows:
                    previous_items.append(
                        {
                            'resource_id': row.resource_id,
                            'resource_name': row.resource_name,
                            'service': row.service,
                            'region': row.region,
                            'resource_type': row.resource_type,
                            'state': row.state,
                            'owner_tag': row.owner_tag,
                            'cost_center_tag': row.cost_center_tag,
                            'fingerprint': row.fingerprint,
                            'payload': json.loads(row.payload_json),
                        }
                    )

            comparison = compare_snapshots(previous_items, current_items)

            run.total_resources = len(current_items)
            run.new_count = comparison['new_count']
            run.removed_count = comparison['removed_count']
            run.changed_count = comparison['changed_count']
            run.status = 'success'
            run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)

            for row in comparison['new_items']:
                _add_finding(
                    db,
                    run=run,
                    ftype='new_resource',
                    severity='medium',
                    title=f'Novo recurso {service.upper()} detectado',
                    description='Recurso não existia na execução anterior.',
                    item=row,
                )

            for row in comparison['changed_items']:
                change_text = _change_details(service, row.get('before', {}), row.get('after', {}))
                _add_finding(
                    db,
                    run=run,
                    ftype='config_change',
                    severity='high',
                    title=f'Recurso {service.upper()} alterado',
                    description=change_text,
                    item=row.get('after', {}),
                )

            for item in current_items:
                if not item.get('owner_tag') or not item.get('cost_center_tag'):
                    _add_finding(
                        db,
                        run=run,
                        ftype='missing_tag',
                        severity='medium',
                        title='Recurso sem tags obrigatórias',
                        description='Owner ou Cost Center ausente.',
                        item=item,
                    )
                if service == 'ec2' and str(item.get('state', '')).lower() == 'stopped':
                    _add_finding(
                        db,
                        run=run,
                        ftype='stopped_instance',
                        severity='medium',
                        title='EC2 stopped detectada',
                        description='Instância parada pode representar desperdício dependendo do contexto.',
                        item=item,
                    )

            previous_total = len(previous_items)
            if previous_total > 0:
                growth_pct = ((len(current_items) - previous_total) / previous_total) * 100.0
                if growth_pct >= settings.growth_threshold_percent:
                    _add_finding(
                        db,
                        run=run,
                        ftype='growth_spike',
                        severity='high',
                        title=f'Crescimento repentino em {service.upper()}',
                        description=f'Crescimento de {growth_pct:.1f}% no total de recursos.',
                        item=None,
                    )

            summary.append(
                {
                    'service': service,
                    'run_id': run.id,
                    'total': run.total_resources,
                    'new': run.new_count,
                    'removed': run.removed_count,
                    'changed': run.changed_count,
                }
            )
        except Exception as exc:
            run.status = 'failed'
            run.error_message = str(exc)
            run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
            summary.append({'service': service, 'run_id': run.id, 'error': str(exc)})

    account.last_collection_at = datetime.now(timezone.utc).replace(tzinfo=None)
    has_errors = any('error' in item for item in summary)
    account.integration_status = 'ok' if not has_errors else 'error: coleta-falhou'
    db.commit()

    return {'account_id': account.id, 'regions': regions, 'summary': summary}


@router.get('/history/{account_id}')
def history(account_id: int, service: str | None = None, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(SnapshotRun).filter(SnapshotRun.aws_account_id == account_id)
    if service:
        query = query.filter(SnapshotRun.service == service.lower())
    rows = query.order_by(SnapshotRun.started_at.desc()).limit(50).all()
    return rows


@router.get('/resources/latest/{account_id}')
def latest_resources(account_id: int, service: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = (
        db.query(SnapshotRun)
        .filter(
            SnapshotRun.aws_account_id == account_id,
            SnapshotRun.service == service.lower(),
            SnapshotRun.status == 'success',
        )
        .order_by(SnapshotRun.finished_at.desc())
        .first()
    )
    if run is None:
        return {'run': None, 'resources': []}

    resources = db.query(ResourceSnapshot).filter(ResourceSnapshot.run_id == run.id).all()
    return {
        'run': {
            'id': run.id,
            'service': run.service,
            'started_at': run.started_at,
            'finished_at': run.finished_at,
            'total_resources': run.total_resources,
            'new_count': run.new_count,
            'removed_count': run.removed_count,
            'changed_count': run.changed_count,
        },
        'resources': resources,
    }
