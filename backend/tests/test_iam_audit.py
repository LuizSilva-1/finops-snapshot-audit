from datetime import datetime, timedelta, timezone

from app.services.iam_audit import collect_iam_audit


class FakeIamClient:
    def get_paginator(self, operation_name):
        if operation_name == 'list_users':
            return FakePaginator([
                {
                    'Users': [
                        {
                            'UserName': 'no-mfa',
                            'Arn': 'arn:aws:iam::123456789012:user/no-mfa',
                            'CreateDate': datetime.now(timezone.utc) - timedelta(days=200),
                            'PasswordLastUsed': datetime.now(timezone.utc) - timedelta(days=200),
                        },
                        {
                            'UserName': 'good-user',
                            'Arn': 'arn:aws:iam::123456789012:user/good-user',
                            'CreateDate': datetime.now(timezone.utc) - timedelta(days=20),
                            'PasswordLastUsed': datetime.now(timezone.utc) - timedelta(days=5),
                        },
                    ]
                }
            ])

        if operation_name == 'list_access_keys':
            return FakeAccessKeyPaginator()

        raise RuntimeError(f'Unexpected paginator: {operation_name}')

    def list_mfa_devices(self, UserName):
        if UserName == 'no-mfa':
            return {'MFADevices': []}
        return {'MFADevices': [{'SerialNumber': 'abc'}]}

    def get_login_profile(self, UserName):
        return {'LoginProfile': {'UserName': UserName}}

    def list_attached_user_policies(self, UserName):
        if UserName == 'no-mfa':
            return {'AttachedPolicies': [{'PolicyName': 'AdministratorAccess', 'PolicyArn': 'arn:aws:iam::aws:policy/AdministratorAccess'}]}
        return {'AttachedPolicies': [{'PolicyName': 'ReadOnlyAccess', 'PolicyArn': 'arn:aws:iam::aws:policy/ReadOnlyAccess'}]}

    def list_user_policies(self, UserName):
        if UserName == 'no-mfa':
            return {'PolicyNames': []}
        return {'PolicyNames': ['InlineReadOnly']}

    def get_access_key_last_used(self, AccessKeyId):
        if AccessKeyId == 'AKIA-NO-MFA-OLD':
            return {'AccessKeyLastUsed': {'LastUsedDate': datetime.now(timezone.utc) - timedelta(days=120)}}
        if AccessKeyId == 'AKIA-NO-MFA-NEVER':
            return {'AccessKeyLastUsed': {}}
        return {'AccessKeyLastUsed': {'LastUsedDate': datetime.now(timezone.utc) - timedelta(days=2)}}


class FakePaginator:
    def __init__(self, pages):
        self.pages = pages

    def paginate(self, **kwargs):
        return self.pages


class FakeAccessKeyPaginator:
    def paginate(self, UserName):
        if UserName == 'no-mfa':
            return [
                {
                    'AccessKeyMetadata': [
                        {
                            'AccessKeyId': 'AKIA-NO-MFA-OLD',
                            'Status': 'Active',
                            'CreateDate': datetime.now(timezone.utc) - timedelta(days=200),
                        },
                        {
                            'AccessKeyId': 'AKIA-NO-MFA-NEVER',
                            'Status': 'Active',
                            'CreateDate': datetime.now(timezone.utc) - timedelta(days=120),
                        },
                    ]
                }
            ]

        return [
            {
                'AccessKeyMetadata': [
                    {
                        'AccessKeyId': 'AKIA-GOOD-1',
                        'Status': 'Inactive',
                        'CreateDate': datetime.now(timezone.utc) - timedelta(days=30),
                    }
                ]
            }
        ]


class FakeSession:
    def client(self, service_name):
        if service_name == 'iam':
            return FakeIamClient()
        raise RuntimeError(f'Unexpected service: {service_name}')


def test_collect_iam_audit_detects_key_and_identity_risks():
    data = collect_iam_audit(
        FakeSession(),
        access_key_old_days=90,
        access_key_unused_days=45,
        user_inactive_days=90,
    )

    summary = data['summary']
    assert summary['users_total'] == 2
    assert summary['users_without_mfa'] == 1
    assert summary['users_with_access_keys'] == 2
    assert summary['access_keys_total'] == 3
    assert summary['keys_old'] >= 2
    assert summary['keys_never_used'] == 1
    assert summary['keys_unused_long_time'] == 1
    assert summary['users_with_admin_privileges'] == 1

    finding_types = {f['type'] for f in data['findings']}
    assert 'user_without_mfa' in finding_types
    assert 'access_key_never_used' in finding_types
    assert 'access_key_unused_long_time' in finding_types
    assert 'access_key_old' in finding_types
    assert 'user_admin_privileges' in finding_types
