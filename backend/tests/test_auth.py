import pytest
from fastapi import HTTPException

from app.routers import auth
from app.schemas import LoginRequest, UserCreate


def test_register_and_login_success(db_session, monkeypatch):
    monkeypatch.setattr(auth, "hash_password", lambda password: f"hashed::{password}")
    monkeypatch.setattr(
        auth,
        "verify_password",
        lambda plain_password, password_hash: password_hash == f"hashed::{plain_password}",
    )

    created = auth.register(UserCreate(email="User@Test.com", password="StrongPass123"), db_session)
    assert created.email == "user@test.com"

    token = auth.login(LoginRequest(email="User@Test.com", password="StrongPass123"), db_session)
    assert token.token_type == "bearer"
    assert isinstance(token.access_token, str)
    assert token.access_token


def test_register_duplicate_email_returns_409(db_session, monkeypatch):
    monkeypatch.setattr(auth, "hash_password", lambda password: f"hashed::{password}")

    auth.register(UserCreate(email="dup@example.com", password="StrongPass123"), db_session)

    with pytest.raises(HTTPException) as exc:
        auth.register(UserCreate(email="dup@example.com", password="StrongPass123"), db_session)

    assert exc.value.status_code == 409


def test_login_with_invalid_password_returns_401(db_session, monkeypatch):
    monkeypatch.setattr(auth, "hash_password", lambda password: f"hashed::{password}")
    monkeypatch.setattr(auth, "verify_password", lambda plain_password, password_hash: False)

    auth.register(UserCreate(email="wrong@example.com", password="StrongPass123"), db_session)

    with pytest.raises(HTTPException) as exc:
        auth.login(LoginRequest(email="wrong@example.com", password="InvalidPass123"), db_session)

    assert exc.value.status_code == 401
