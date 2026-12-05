"""Small command-line helpers.

uv run python -m app.cli init-demo    # create the demo workspace + demo analyst
uv run python -m app.cli load-demo    # also import the demo spreadsheets, PDFs and 3 cases
"""

import sys

from app.config import get_settings
from app.db.session import get_sessionmaker
from app.services.demo import load_demo
from app.services.workspaces import DEMO_USER_EMAIL, ensure_demo_workspace


def main(argv: list[str]) -> int:
    if argv not in (["init-demo"], ["load-demo"]):
        print(__doc__)
        return 2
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
