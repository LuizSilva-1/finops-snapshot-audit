from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError


def _tag_map(tags: list[dict[str, Any]] | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for tag in tags or []:
        key = str(tag.get('Key') or '').strip()
        value = str(tag.get('Value') or '').strip()
        if key:
            result[key] = value
            result[key.lower()] = value
    return result


def _fingerprint(payload: dict[str, Any], fields: list[str]) -> str:
    base = '|'.join(str(payload.get(f) or '') for f in fields)
    return hashlib.sha1(base.encode('utf-8')).hexdigest()


def build_session(*, role_arn: str, external_id: str | None, base_credentials: dict[str, str] | None = None) -> boto3.Session:
    sts = boto3.client('sts', **(base_credentials or {}))
    kwargs: dict[str, Any] = {
        'RoleArn': role_arn,
        'RoleSessionName': 'finops-investigator',
        'DurationSeconds': 3600,
    }
    if external_id:
        kwargs['ExternalId'] = external_id

    assumed = sts.assume_role(**kwargs)
    creds = assumed['Credentials']
    return boto3.Session(
        aws_access_key_id=creds['AccessKeyId'],
        aws_secret_access_key=creds['SecretAccessKey'],
        aws_session_token=creds['SessionToken'],
    )


def collect_ec2(session: boto3.Session, *, account_id: str, regions: list[str]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for region in regions:
        ec2 = session.client('ec2', region_name=region)
        paginator = ec2.get_paginator('describe_instances')
        for page in paginator.paginate():
            for reservation in page.get('Reservations', []):
                for inst in reservation.get('Instances', []):
                    tags = _tag_map(inst.get('Tags', []))
                    resource_id = str(inst.get('InstanceId') or '')
                    if not resource_id:
                        continue
                    payload = {
                        'service': 'ec2',
                        'account_id': account_id,
                        'region': region,
                        'resource_id': resource_id,
                        'resource_name': tags.get('Name') or tags.get('name') or resource_id,
                        'resource_type': inst.get('InstanceType'),
                        'state': str(inst.get('State', {}).get('Name') or 'unknown'),
                        'owner_tag': tags.get('Owner') or tags.get('owner'),
                        'cost_center_tag': tags.get('CostCenter') or tags.get('cost-center') or tags.get('centro_custo'),
                        'created_at_aws': (inst.get('LaunchTime').isoformat() if inst.get('LaunchTime') else None),
                        'raw': inst,
                    }
                    payload['fingerprint'] = _fingerprint(payload, ['resource_type', 'state', 'region', 'owner_tag', 'cost_center_tag'])
                    items.append(payload)
    return items


def collect_rds(session: boto3.Session, *, account_id: str, regions: list[str]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for region in regions:
        rds = session.client('rds', region_name=region)
        paginator = rds.get_paginator('describe_db_instances')
        for page in paginator.paginate():
            for db in page.get('DBInstances', []):
                resource_id = str(db.get('DBInstanceIdentifier') or '')
                if not resource_id:
                    continue
                tags: dict[str, str] = {}
                arn = db.get('DBInstanceArn')
                if arn:
                    try:
                        tag_resp = rds.list_tags_for_resource(ResourceName=arn)
                        tags = _tag_map(tag_resp.get('TagList', []))
                    except (ClientError, BotoCoreError):
                        tags = {}

                payload = {
                    'service': 'rds',
                    'account_id': account_id,
                    'region': region,
                    'resource_id': resource_id,
                    'resource_name': resource_id,
                    'resource_type': db.get('DBInstanceClass'),
                    'state': str(db.get('DBInstanceStatus') or 'unknown'),
                    'owner_tag': tags.get('Owner') or tags.get('owner'),
                    'cost_center_tag': tags.get('CostCenter') or tags.get('cost-center') or tags.get('centro_custo'),
                    'created_at_aws': (db.get('InstanceCreateTime').isoformat() if db.get('InstanceCreateTime') else None),
                    'engine': db.get('Engine'),
                    'engine_version': db.get('EngineVersion'),
                    'allocated_storage': db.get('AllocatedStorage'),
                    'storage_type': db.get('StorageType'),
                    'multi_az': db.get('MultiAZ'),
                    'raw': db,
                }
                payload['fingerprint'] = _fingerprint(
                    payload,
                    ['resource_type', 'state', 'region', 'allocated_storage', 'multi_az', 'storage_type', 'owner_tag', 'cost_center_tag'],
                )
                items.append(payload)
    return items


def lookup_creator(session: boto3.Session, *, region: str, resource_id: str) -> tuple[str | None, str | None]:
    # Best effort: CloudTrail pode não ter evento no período/retenção.
    try:
        ct = session.client('cloudtrail', region_name=region)
        events = ct.lookup_events(
            LookupAttributes=[{'AttributeKey': 'ResourceName', 'AttributeValue': resource_id}],
            MaxResults=5,
        ).get('Events', [])
        if not events:
            return None, None
        event = events[0]
        event_data = json.loads(event.get('CloudTrailEvent') or '{}')
        user_identity = event_data.get('userIdentity', {})
        arn = user_identity.get('arn') or event.get('Username')
        event_time = event.get('EventTime')
        return str(arn) if arn else None, event_time.isoformat() if isinstance(event_time, datetime) else None
    except Exception:
        return None, None
