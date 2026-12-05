"""Small command-line helpers.

uv run python -m app.cli init-demo    # create the demo workspace + demo analyst
"""

import sys

from app.db.session import get_sessionmaker
from app.services.workspaces import ensure_demo_workspace


def main(argv: list[str]) -> int:
    if argv != ["init-demo"]:
        print(__doc__)
        return 2
    factory = get_sessionmaker()
    if factory is None:
        print("DATABASE_URL is not set (see .env.example).")
        return 1
    with factory() as session:
        workspace = ensure_demo_workspace(session)
        print(f"Demo workspace ready: {workspace.name} ({workspace.id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
