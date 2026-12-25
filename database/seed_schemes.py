"""Seeds the SQLite schemes table from data/schemes.json using absolute repo paths."""

from contextlib import closing
import json
from pathlib import Path
from typing import Optional

from database.db import get_connection, init_db

DEFAULT_SCHEMES_JSON_PATH = Path(__file__).resolve().parents[1] / "data" / "schemes.json"


def seed_schemes(
    schemes_json_path: Optional[Path] = None, db_path: Optional[Path] = None
) -> int:
    """Create tables if missing and populate the schemes table when empty."""
    init_db(db_path)
    source = Path(schemes_json_path) if schemes_json_path else DEFAULT_SCHEMES_JSON_PATH
    if not source.exists():
        return 0

    with closing(get_connection(db_path)) as conn:
        count = conn.execute("SELECT COUNT(*) FROM schemes").fetchone()[0]
        if count > 0:
            return 0

        schemes = json.loads(source.read_text(encoding="utf-8"))
        with conn:
            for scheme in schemes:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO schemes (name, aliases_json, benefit, eligibility, url)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        scheme["name"],
                        json.dumps(scheme.get("aliases", [])),
                        scheme["benefit"],
                        scheme["eligibility"],
                        scheme["url"],
                    ),
                )
        return len(schemes)


def seed_schemes_if_empty(
    schemes_json_path: Optional[Path] = None, db_path: Optional[Path] = None
) -> int:
    """Backward-compatible wrapper around seed_schemes()."""
    return seed_schemes(schemes_json_path=schemes_json_path, db_path=db_path)


if __name__ == "__main__":
    inserted = seed_schemes()
    print(f"Seeded {inserted} schemes into SQLite.")
