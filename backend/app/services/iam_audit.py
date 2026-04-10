from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError


def _as_naive_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _days_since(value: datetime | None) -> int | None:
    dt = _as_naive_utc(value)
    if dt is None:
        return None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return max(0, int((now - dt).total_seconds() // 86400))


def _has_admin_policy(attached_policies: list[dict[str, Any]], inline_policy_names: list[str]) -> bool:
    for policy in attached_policies:
        arn = str(policy.get("PolicyArn") or "").lower()
        name = str(policy.get("PolicyName") or "").lower()
        if "administratoraccess" in arn or "administratoraccess" in name:
            return True
    for name in inline_policy_names:
        if "admin" in str(name).lower():
            return True
    return False


def collect_iam_audit(
    session,
    *,
    access_key_old_days: int = 90,
    access_key_unused_days: int = 45,
    user_inactive_days: int = 90,
) -> dict[str, Any]:
    iam = session.client("iam")

    users_total = 0
    users_without_mfa = 0
    users_with_access_keys = 0
    users_without_recent_console_login = 0
    users_without_policies = 0
    users_with_admin_privileges = 0

    total_keys = 0
    active_keys = 0
    inactive_keys = 0
    keys_never_used = 0
    keys_unused_long_time = 0
    keys_old = 0

    findings: list[dict[str, Any]] = []
    users: list[dict[str, Any]] = []
    warnings: list[str] = []

    paginator = iam.get_paginator("list_users")
    for page in paginator.paginate():
        for user in page.get("Users", []) or []:
            user_name = str(user.get("UserName") or "")
            if not user_name:
                continue

            users_total += 1

            mfa_devices = iam.list_mfa_devices(UserName=user_name).get("MFADevices", []) or []
            mfa_enabled = len(mfa_devices) > 0
            if not mfa_enabled:
                users_without_mfa += 1
                findings.append(
                    {
                        "severity": "high",
                        "type": "user_without_mfa",
                        "title": "Usuario IAM sem MFA",
                        "user_name": user_name,
                        "message": "Habilite MFA para reduzir risco de comprometimento de credenciais.",
                    }
                )

            password_last_used = _as_naive_utc(user.get("PasswordLastUsed"))
            days_since_password = _days_since(password_last_used)

            console_password_enabled = False
            try:
                iam.get_login_profile(UserName=user_name)
                console_password_enabled = True
            except ClientError as exc:
                if (exc.response.get("Error") or {}).get("Code") not in {"NoSuchEntity", "AccessDenied"}:
                    warnings.append(f"Falha ao consultar login profile de {user_name}: {exc}")
            except BotoCoreError as exc:
                warnings.append(f"Falha ao consultar login profile de {user_name}: {exc}")

            if (
                console_password_enabled
                and days_since_password is not None
                and days_since_password >= max(1, int(user_inactive_days))
            ):
                users_without_recent_console_login += 1
                findings.append(
                    {
                        "severity": "medium",
                        "type": "user_console_inactive",
                        "title": "Usuario sem login recente no console",
                        "user_name": user_name,
                        "message": f"Sem acesso recente ao console ha {days_since_password} dias.",
                    }
                )

            attached_policies = iam.list_attached_user_policies(UserName=user_name).get("AttachedPolicies", []) or []
            inline_policy_names = iam.list_user_policies(UserName=user_name).get("PolicyNames", []) or []
            has_policies = bool(attached_policies or inline_policy_names)
            if not has_policies:
                users_without_policies += 1
                findings.append(
                    {
                        "severity": "low",
                        "type": "user_without_policies",
                        "title": "Usuario sem politica associada",
                        "user_name": user_name,
                        "message": "Usuario sem politica inline ou managed policy associada.",
                    }
                )

            has_admin_privileges = _has_admin_policy(attached_policies, inline_policy_names)
            if has_admin_privileges:
                users_with_admin_privileges += 1
                findings.append(
                    {
                        "severity": "high",
                        "type": "user_admin_privileges",
                        "title": "Usuario com privilegios elevados",
                        "user_name": user_name,
                        "message": "Revisar principio de menor privilegio e necessidade de acesso administrativo.",
                    }
                )

            access_key_rows: list[dict[str, Any]] = []
            key_paginator = iam.get_paginator("list_access_keys")
            for key_page in key_paginator.paginate(UserName=user_name):
                for key in key_page.get("AccessKeyMetadata", []) or []:
                    access_key_id = str(key.get("AccessKeyId") or "")
                    if not access_key_id:
                        continue

                    total_keys += 1
                    key_status = str(key.get("Status") or "Unknown")
                    key_status_lower = key_status.lower()

                    if key_status_lower == "active":
                        active_keys += 1
                    else:
                        inactive_keys += 1

                    key_create_date = _as_naive_utc(key.get("CreateDate"))
                    key_age_days = _days_since(key_create_date)

                    last_used_info = iam.get_access_key_last_used(AccessKeyId=access_key_id).get("AccessKeyLastUsed", {})
                    last_used_date = _as_naive_utc(last_used_info.get("LastUsedDate"))
                    last_used_days = _days_since(last_used_date)

                    issue_flags: list[str] = []
                    if key_age_days is not None and key_age_days >= max(1, int(access_key_old_days)):
                        keys_old += 1
                        issue_flags.append("access_key_old")

                    if key_status_lower == "active":
                        if last_used_date is None:
                            keys_never_used += 1
                            issue_flags.append("access_key_never_used")
                        elif last_used_days is not None and last_used_days >= max(1, int(access_key_unused_days)):
                            keys_unused_long_time += 1
                            issue_flags.append("access_key_unused_long_time")

                    if "access_key_never_used" in issue_flags:
                        findings.append(
                            {
                                "severity": "high",
                                "type": "access_key_never_used",
                                "title": "Access Key ativa nunca utilizada",
                                "user_name": user_name,
                                "access_key_id": access_key_id,
                                "message": "Remover ou desativar chave ativa nunca utilizada.",
                            }
                        )
                    if "access_key_unused_long_time" in issue_flags:
                        findings.append(
                            {
                                "severity": "medium",
                                "type": "access_key_unused_long_time",
                                "title": "Access Key ativa sem uso recente",
                                "user_name": user_name,
                                "access_key_id": access_key_id,
                                "message": f"Sem uso ha {last_used_days} dias.",
                            }
                        )
                    if "access_key_old" in issue_flags:
                        findings.append(
                            {
                                "severity": "medium",
                                "type": "access_key_old",
                                "title": "Access Key antiga",
                                "user_name": user_name,
                                "access_key_id": access_key_id,
                                "message": f"Chave criada ha {key_age_days} dias (rotacionar).",
                            }
                        )

                    access_key_rows.append(
                        {
                            "access_key_id": access_key_id,
                            "status": key_status,
                            "create_date": key_create_date.isoformat() if key_create_date else None,
                            "key_age_days": key_age_days,
                            "last_used_date": last_used_date.isoformat() if last_used_date else None,
                            "last_used_days": last_used_days,
                            "issue_flags": issue_flags,
                        }
                    )

            if access_key_rows:
                users_with_access_keys += 1

            active_programmatic = any(str(k.get("status") or "").lower() == "active" for k in access_key_rows)
            if active_programmatic and not console_password_enabled:
                findings.append(
                    {
                        "severity": "low",
                        "type": "programmatic_user_review",
                        "title": "Usuario programatico - avaliar migracao para role",
                        "user_name": user_name,
                        "message": "Avaliar substituicao de IAM User por IAM Role para reduzir gestao de chaves.",
                    }
                )

            users.append(
                {
                    "user_name": user_name,
                    "arn": user.get("Arn"),
                    "created_at": (_as_naive_utc(user.get("CreateDate")).isoformat() if user.get("CreateDate") else None),
                    "mfa_enabled": mfa_enabled,
                    "console_password_enabled": console_password_enabled,
                    "password_last_used": password_last_used.isoformat() if password_last_used else None,
                    "password_last_used_days": days_since_password,
                    "has_policies": has_policies,
                    "has_admin_privileges": has_admin_privileges,
                    "access_keys_count": len(access_key_rows),
                    "access_keys": access_key_rows,
                }
            )

    findings.sort(key=lambda row: ({"high": 0, "medium": 1, "low": 2}.get(str(row.get("severity")), 3), row.get("user_name") or ""))

    risk_score = max(
        0,
        100
        - (users_without_mfa * 8)
        - (keys_never_used * 7)
        - (keys_unused_long_time * 4)
        - (users_with_admin_privileges * 8)
        - (users_without_recent_console_login * 3),
    )

    return {
        "summary": {
            "users_total": users_total,
            "users_without_mfa": users_without_mfa,
            "users_with_access_keys": users_with_access_keys,
            "users_without_recent_console_login": users_without_recent_console_login,
            "users_without_policies": users_without_policies,
            "users_with_admin_privileges": users_with_admin_privileges,
            "access_keys_total": total_keys,
            "active_access_keys": active_keys,
            "inactive_access_keys": inactive_keys,
            "keys_never_used": keys_never_used,
            "keys_unused_long_time": keys_unused_long_time,
            "keys_old": keys_old,
            "risk_score": round(float(risk_score), 1),
        },
        "thresholds": {
            "access_key_old_days": int(access_key_old_days),
            "access_key_unused_days": int(access_key_unused_days),
            "user_inactive_days": int(user_inactive_days),
        },
        "findings": findings[:500],
        "users": users,
        "warnings": warnings,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
