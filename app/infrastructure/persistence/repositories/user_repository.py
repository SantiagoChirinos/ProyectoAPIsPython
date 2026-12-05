from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.domain.entities.user import User
from app.domain.exceptions import DuplicateEmailError
from app.infrastructure.persistence.mappers import user_domain_to_model, user_model_to_domain
from app.infrastructure.persistence.models import UserModel


class SqlModelUserRepository:
    """SQLModel/PostgreSQL implementation of UserRepositoryProtocol."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: UUID) -> User | None:
        statement = select(UserModel).where(UserModel.id == user_id)
        model = self._session.exec(statement).first()
        return user_model_to_domain(model) if model is not None else None

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        statement = select(UserModel).where(UserModel.email == normalized)
        model = self._session.exec(statement).first()
        return user_model_to_domain(model) if model is not None else None

    def save(self, user: User) -> User:
        model = user_domain_to_model(user)
        self._session.add(model)
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise DuplicateEmailError(f"Email already registered: {user.email}") from exc
        self._session.refresh(model)
        return user_model_to_domain(model)
