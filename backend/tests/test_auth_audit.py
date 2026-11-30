from unittest.mock import AsyncMock

import pytest

from backend.database.collections import USERS
from backend.routers import auth


class FakeUsers:
    def __init__(self, user):
        self.user = user

    async def find_one(self, query):
        return self.user

    async def update_one(self, query, update):
        return None


class FakeDatabase:
    def __init__(self, user):
        self.users = FakeUsers(user)

    def __getitem__(self, collection):
        assert collection == USERS
        return self.users


@pytest.mark.asyncio
async def test_successful_login_records_audit_event(monkeypatch):
    user = {
        "_id": "user-123",
        "email": "admin@example.com",
        "name": "Admin",
        "role": "admin",
        "active": True,
        "password_hash": "hashed-password",
    }
    audit = AsyncMock()
    monkeypatch.setattr(auth, "get_db", lambda: FakeDatabase(user))
    monkeypatch.setattr(auth, "verify_password", lambda password, hashed: True)
    monkeypatch.setattr(auth, "create_access_token", lambda profile: "test-token")
    monkeypatch.setattr(auth, "record_audit", audit)

    result = await auth.login(auth.LoginRequest(email="admin@example.com", password="valid-password"))

    assert result.access_token == "test-token"
    audit.assert_awaited_once_with(
        {"id": "user-123", "email": "admin@example.com", "role": "admin"},
        "auth.login",
        "session",
    )
