from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class UserOut(BaseModel):
    id: int
    email: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AwsAccountCreate(BaseModel):
    name: str
    account_id: str
    role_arn: str
    external_id: str | None = None
    default_region: str = 'us-east-1'


class AwsAccountOut(BaseModel):
    id: int
    name: str
    account_id: str
    role_arn: str
    default_region: str
    integration_status: str
    last_collection_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class AwsBaseCredentialsIn(BaseModel):
    access_key_id: str = Field(min_length=16)
    secret_access_key: str = Field(min_length=20)
    session_token: str | None = None


class AwsBaseCredentialsStatusOut(BaseModel):
    configured: bool
    updated_at: datetime | None = None


class CollectionRequest(BaseModel):
    aws_account_id: int
    services: list[str] = Field(default_factory=lambda: ['ec2', 'rds'])
    regions: list[str] | None = None
    include_audit: bool = True


class FindingOut(BaseModel):
    id: int
    finding_type: str
    severity: str
    title: str
    description: str
    service: str
    resource_id: str | None
    resource_name: str | None
    region: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
