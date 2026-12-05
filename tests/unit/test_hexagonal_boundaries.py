import ast
from pathlib import Path

FORBIDDEN_ROOT_MODULES = {
    "fastapi",
    "starlette",
    "sqlmodel",
    "sqlalchemy",
    "alembic",
    "jwt",
    "argon2",
    "pydantic",
    "pydantic_settings",
    "psycopg",
}


def _collect_imports(file_path: Path) -> list[str]:
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.append(node.module)
    return imports


def test_domain_and_application_do_not_import_infrastructure_or_frameworks() -> None:
    project_root = Path(__file__).resolve().parents[2]
    core_dirs = [project_root / "app" / "domain", project_root / "app" / "application"]

    violations: list[str] = []
    for core_dir in core_dirs:
        for py_file in core_dir.rglob("*.py"):
            for mod in _collect_imports(py_file):
                root_mod = mod.split(".")[0]
                if root_mod in FORBIDDEN_ROOT_MODULES or mod.startswith("app.infrastructure"):
                    violations.append(f"{py_file.relative_to(project_root)} imports {mod}")

    assert not violations, f"Hexagonal boundary violations found: {violations}"
