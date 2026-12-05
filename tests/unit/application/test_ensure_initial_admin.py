from app.application.use_cases.auth.ensure_initial_admin import EnsureInitialAdminUseCase
from app.domain.enums import UserRole
from tests.fakes.in_memory_auth import FakePasswordHasher, FixedClock, InMemoryUserRepository


def test_ensure_initial_admin_creates_admin_when_missing_and_is_idempotent() -> None:
    repo = InMemoryUserRepository()
    hasher = FakePasswordHasher()
    clock = FixedClock()
    use_case = EnsureInitialAdminUseCase(user_repository=repo, password_hasher=hasher, clock=clock)

    first = use_case.execute(email="Admin@Example.com", password="adminpassword")
    second = use_case.execute(email="admin@example.com", password="adminpassword")

    assert first.id == second.id
    assert first.role == UserRole.ADMIN
    assert first.email == "admin@example.com"
    assert len(repo._users) == 1
