from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)


class AwsAccount(Base):
    __tablename__ = 'aws_accounts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    role_arn: Mapped[str] = mapped_column(String(512), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    default_region: Mapped[str] = mapped_column(String(64), default='us-east-1', nullable=False)
    integration_status: Mapped[str] = mapped_column(String(32), default='pending', nullable=False)
    last_collection_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)


class AwsBaseCredential(Base):
    __tablename__ = 'aws_base_credentials'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    access_key_id_enc: Mapped[str] = mapped_column(Text, nullable=False)
    secret_access_key_enc: Mapped[str] = mapped_column(Text, nullable=False)
    session_token_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)


class SnapshotRun(Base):
    __tablename__ = 'snapshot_runs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    aws_account_id: Mapped[int] = mapped_column(ForeignKey('aws_accounts.id'), nullable=False, index=True)
    service: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default='running', nullable=False)

    total_resources: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    removed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    changed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    resources: Mapped[list['ResourceSnapshot']] = relationship(back_populates='run', cascade='all, delete-orphan')


class ResourceSnapshot(Base):
    __tablename__ = 'resource_snapshots'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[int] = mapped_column(ForeignKey('snapshot_runs.id', ondelete='CASCADE'), nullable=False, index=True)
    aws_account_id: Mapped[int] = mapped_column(ForeignKey('aws_accounts.id'), nullable=False, index=True)

    service: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    resource_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    resource_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    region: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    state: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(255), nullable=False)

    created_at_aws: Mapped[str | None] = mapped_column(String(64), nullable=True)
    owner_tag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cost_center_tag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)

    creator_arn: Mapped[str | None] = mapped_column(String(512), nullable=True)
    creator_event_time: Mapped[str | None] = mapped_column(String(64), nullable=True)

    run: Mapped['SnapshotRun'] = relationship(back_populates='resources')


class FinopsFinding(Base):
    __tablename__ = 'finops_findings'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey('snapshot_runs.id'), nullable=True, index=True)
    aws_account_id: Mapped[int] = mapped_column(ForeignKey('aws_accounts.id'), nullable=False, index=True)

    finding_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default='medium', nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    service: Mapped[str] = mapped_column(String(32), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    resource_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    region: Mapped[str | None] = mapped_column(String(64), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default='open', nullable=False)
    estimated_monthly_impact: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)
