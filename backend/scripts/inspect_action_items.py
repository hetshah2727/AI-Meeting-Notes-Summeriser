from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import text
from backend.app.database import engine


def main() -> None:
    if engine is None:
        print("No engine configured")
        return

    with engine.connect() as conn:
        rows = conn.execute(
            text("select column_name from information_schema.columns where table_name='action_items' order by ordinal_position")
        ).all()
        print([r[0] for r in rows])


if __name__ == '__main__':
    main()
