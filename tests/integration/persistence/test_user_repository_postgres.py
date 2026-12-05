from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.application.use_cases.auth.ensure_initial_admin import EnsureInitialAdminUseCase
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import DuplicateEmailError
from app.infrastructure.config.database import get_engine
from app.infrastructure.persistence.models import UserModel
from app.infrastructure.persistence.repositories.user_repository import SqlModelUserRepository
from app.infrastructure.security.clock import SystemUtcClock
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


def _postgres_is_reachable() -> bool:
    try:
        with Session(get_engine()) as session:
            session.exec(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.mark.skipif(not _postgres_is_reachable(), reason="PostgreSQL not reachable in this env")
def test_sqlmodel_user_repository_crud_and_duplicate_email_on_postgres() -> None:
    email = f"pg_test_{uuid4().hex}@example.com"
    user_id = uuid4()
    with Session(get_engine()) as session:
        repo = SqlModelUserRepository(session=session)
        try:
            saved = repo.save(
                User(
                    id=user_id,
                    email=email,
                    password_hash="hashed_pg_secret",
                    role=UserRole.CUSTOMER,
                    created_at=datetime.now(timezone.utc),
                )
            )
            assert saved.id == user_id
            assert repo.get_by_id(user_id) is not None
            assert repo.get_by_email(email.upper()) is not None

            with pytest.raises(DuplicateEmailError):
                repo.save(
                    User(
                        id=uuid4(),
                        email=email,
                        password_hash="other_hash",
                        role=UserRole.CUSTOMER,
                        created_at=datetime.now(timezone.utc),
                    )
                )
        finally:
            record = session.get(UserModel, user_id)
            if record is not None:
                session.delete(record)
                session.commit()


@pytest.mark.skipif(not _postgres_is_reachable(), reason="PostgreSQL not reachable in this env")
def test_ensure_initial_admin_is_idempotent_on_postgres() -> None:
    email = f"pg_admin_{uuid4().hex}@example.com"
    created_id = None
    with Session(get_engine()) as session:
        repo = SqlModelUserRepository(session=session)
        use_case = EnsureInitialAdminUseCase(
            user_repository=repo,
            password_hasher=Argon2PasswordHasher(),
            clock=SystemUtcClock(),
        )
        try:
            first = use_case.execute(email=email, password="admin-secret-password")
            second = use_case.execute(email=email, password="admin-secret-password")
            created_id = first.id
            assert first.id == second.id
            assert first.role == UserRole.ADMIN
        finally:
            if created_id is not None:
                record = session.get(UserModel, created_id)
                if record is not None:
                    session.delete(record)
                    session.commit()
