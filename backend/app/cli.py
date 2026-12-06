"""Small command-line helpers.

uv run python -m app.cli init-demo    # create the demo workspace + demo analyst
uv run python -m app.cli load-demo    # also import the demo spreadsheets, PDFs and 3 cases
uv run python -m app.cli reset-demo   # wipe the demo workspace, reload it, analyse the cases
uv run python -m app.cli benchmark    # run the Stage 7 benchmark, write docs/benchmark/
"""

import sys

from app.config import get_settings
from app.db.session import get_sessionmaker
from app.services.demo import load_demo, reset_demo
from app.services.workspaces import DEMO_USER_EMAIL, ensure_demo_workspace


def main(argv: list[str]) -> int:
    if argv not in (["init-demo"], ["load-demo"], ["reset-demo"], ["benchmark"]):
        print(__doc__)
        return 2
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
                f"{added['cases']} cases (existing items were kept)."
            )
        if argv == ["reset-demo"]:
            result = reset_demo(session, workspace, DEMO_USER_EMAIL, get_settings().upload_dir)
            print(
                f"Demo reset: {result['cases']} cases, {result['documents']} documents, "
                f"{result['open_flags']} open flags after analysis."
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
