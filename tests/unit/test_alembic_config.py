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


def test_alembic_revision_ids_fit_in_version_table() -> None:
    # `alembic_version.version_num` es VARCHAR(32): un id más largo rompe `alembic upgrade`.
    from alembic.script import ScriptDirectory

    project_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(project_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(project_root / "alembic"))
    revisions = list(ScriptDirectory.from_config(cfg).walk_revisions())

    assert revisions
    too_long = [rev.revision for rev in revisions if len(rev.revision) > 32]
    assert too_long == []
