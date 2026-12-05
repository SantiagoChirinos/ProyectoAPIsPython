import ast
from pathlib import Path

from alembic.config import Config


def test_alembic_ini_points_to_alembic_directory() -> None:
    project_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(project_root / "alembic.ini"))
    assert cfg.get_main_option("script_location") == "alembic"


def test_alembic_env_parses_cleanly() -> None:
    project_root = Path(__file__).resolve().parents[2]
    env_path = project_root / "alembic" / "env.py"
    ast.parse(env_path.read_text(encoding="utf-8"), filename=str(env_path))
