import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator (FIXED VERSION)
# -----------------------------------------------------------------------------
# The previous revision exposed its output location via the flag `--output`.
# The evaluation harness, however, invokes the script with `--db_path <file>`.
# This patch makes both spellings accepted (they are aliases pointing to the
# same underlying value) so either call-site will work.
# -----------------------------------------------------------------------------


###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the schema required to store reorganisation-item data."""

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reorganization_items (
            year INTEGER NOT NULL,
            component TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            is_total INTEGER NOT NULL CHECK(is_total IN (0,1))
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the minimal synthetic rows mirroring the scenario numbers."""

    rows = [
        (2013, "labor-related deemed claim", 1733.0, 0),
        (2013, "aircraft and facility financing renegotiations and rejections", 320.0, 0),
        (2013, "fair value of conversion discount", 218.0, 0),
        (2013, "professional fees", 199.0, 0),
        (2013, "other", 170.0, 0),
        (2013, "total reorganization items net", 2640.0, 1),
    ]

    conn.executemany(
        """
        INSERT INTO reorganization_items (year, component, amount_millions, is_total)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


###############################################################################
# Main entry-point
###############################################################################

def main(db_path: str) -> None:
    """Create & populate the SQLite DB at *db_path*."""

    # Ensure parent directory exists so `sqlite3.connect` doesn't explode.
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")

    # Accept *either* --db_path or --output for backwards compatibility.
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--db_path", help="Destination path for the SQLite DB")
    group.add_argument("--output", help="(Alias for --db_path) Destination path for the SQLite DB")

    args = parser.parse_args()

    destination = args.db_path or args.output  # whichever was supplied
    main(destination)
