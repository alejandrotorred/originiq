"""Small command-line helpers.

uv run python -m app.cli init-demo    # create the demo workspace + demo analyst
uv run python -m app.cli load-demo    # also import the demo spreadsheets, PDFs and 3 cases
uv run python -m app.cli reset-demo   # wipe the demo workspace, reload it, analyse the cases
uv run python -m app.cli benchmark    # run the Stage 7 benchmark, write docs/benchmark/
uv run python -m app.cli prestart     # before serving: check settings, migrate, load demo
"""

import sys
from pathlib import Path

from app.config import check_production_settings, get_settings
from app.db.session import get_sessionmaker
from app.services.demo import load_demo, reset_demo
from app.services.workspaces import DEMO_USER_EMAIL, ensure_demo_workspace


def main(argv: list[str]) -> int:
    if argv not in (["init-demo"], ["load-demo"], ["reset-demo"], ["benchmark"], ["prestart"]):
        print(__doc__)
        return 2
    if argv == ["prestart"]:
        return prestart()
    if argv == ["benchmark"]:
        from app.services.benchmark import main as benchmark_main

        return benchmark_main()
    factory = get_sessionmaker()
    if factory is None:
        print("DATABASE_URL is not set (see .env.example).")
        return 1
    with factory() as session:
        workspace = ensure_demo_workspace(session)
        print(f"Demo workspace ready: {workspace.name} ({workspace.id})")
        if argv == ["load-demo"]:
            added = load_demo(session, workspace, DEMO_USER_EMAIL, get_settings().upload_dir)
            print(
                f"Added {added['spreadsheets']} spreadsheets, {added['documents']} documents, "
                f"{added['cases']} cases, {added['requirements']} checklist items "
                "(existing items were kept)."
            )
        if argv == ["reset-demo"]:
            result = reset_demo(session, workspace, DEMO_USER_EMAIL, get_settings().upload_dir)
            print(
                f"Demo reset: {result['cases']} cases, {result['documents']} documents, "
                f"{result['open_flags']} open flags after analysis."
            )
    return 0


BACKEND_DIR = Path(__file__).resolve().parents[1]


def prestart() -> int:
    """Run once before each start of the server (see scripts/start.sh).

    1. Refuse unsafe production settings before touching the database.
    2. Bring the schema up to date (alembic upgrade head).
    3. Create the demo workspace and load the demo data. Both steps keep what is
       already there, so running this on every start is safe.
    """
    settings = get_settings()
    problems = check_production_settings(settings)
    if problems:
        print("Refusing to start; fix these settings first:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    if not settings.database_url:
        print("DATABASE_URL is not set (see .env.example).")
        return 1

    from alembic.config import Config

    from alembic import command

    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    print("Database schema is up to date.")
    return main(["load-demo"])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
